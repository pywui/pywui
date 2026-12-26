"""The TypeScript client: what `pywui gen-ts` promises, checked by TypeScript itself."""

import shutil
import subprocess
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import Any, Generic, Literal, Optional, TypeVar, Union
from uuid import UUID

import anyio
import pytest
from pydantic import BaseModel, Field, JsonValue
from pydantic.alias_generators import to_camel
from pywui import Commands, JavaScriptChannelId
from pywui_core._gen_ts import _js_names  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).parents[3]
T = TypeVar("T")


class Color(Enum):
    RED = "red"
    BLUE = "blue"


class Page(BaseModel, Generic[T]):
    items: list[T]
    next: Optional[int] = None


class Node(BaseModel):
    """A tree.

    @property name - its name
    """

    name: str
    children: list["Node"] = []


class Cat(BaseModel):
    kind: Literal["cat"] = "cat"
    lives: int


class Dog(BaseModel):
    kind: Literal["dog"] = "dog"
    good: bool


class Everything(BaseModel):
    when: datetime
    day: Optional[date] = None
    price: Decimal
    id: UUID
    color: Color
    pet: Union[Cat, Dog] = Field(discriminator="kind")
    pair: tuple[int, str]
    scores: dict[str, float]
    raw: JsonValue
    anything: Any = None
    size: Literal["s", "m"] = "s"


def _app(tmp_path: Path) -> Commands:
    commands = Commands(tmp_path)

    @commands.command()
    async def everything(body: Everything) -> Page[Everything]:
        """All of them. */ is not the end of the comment."""
        return Page(items=[body])

    @commands.command()
    async def tree(body: Node) -> Optional[Node]:
        return body

    @commands.command()
    async def nothing() -> None: ...

    @commands.command()
    async def pages(body: list[int]) -> dict[str, list[Node]]:
        return {str(n): [] for n in body}

    @commands.command()
    async def binary(body: bytes) -> bytes:
        return body

    @commands.command()
    async def stream(body: JavaScriptChannelId) -> None: ...

    @commands.command()
    def sync(body: str) -> int:
        return len(body)

    @commands.command("delete")
    async def remove(body: int) -> None:
        _ = body

    return commands


USAGE = """
import { Channel } from "@tauri-apps/api/core";
import * as api from "./client/apiClient";
export async function main() {
  const page = await api.everything({
    when: "2026-01-01T00:00:00", price: "1.5", id: "x", color: "red", raw: [1, { a: null }],
    pet: { kind: "cat", lives: 9 }, pair: [1, "a"], scores: { a: 1 },
  });
  const lives: number | undefined = page.items[0].pet.kind === "cat" ? page.items[0].pet.lives : undefined;
  const tree = await api.tree({ name: "a", children: [{ name: "b" }] });
  const name: string | undefined = tree?.children?.[0]?.name;
  await api.nothing();
  const pages: Record<string, { name: string }[]> = await api.pages([1, 2]);
  const bytes: ArrayBuffer = await api.binary(new ArrayBuffer(2));
  await api.stream(new Channel<number>((n) => n));
  const n: number = await api.sync("a");
  await api.delete_(1);
  // @ts-expect-error a wrong name
  await api.sync(1);
  // @ts-expect-error a wrong color
  await api.everything({ color: "green" });
  return [lives, name, pages, bytes, n];
}
"""


def test_the_client_compiles(tmp_path: Path) -> None:
    npm = shutil.which("npm")
    if npm is None:
        pytest.skip("needs npm")
    commands = _app(tmp_path)
    (tmp_path / "package.json").write_text('{"private": true, "type": "module"}')
    package = ROOT / "packages" / "pywui"
    if not (package / "dist").is_dir():
        pytest.skip("needs packages/pywui, built")
    subprocess.run(
        [
            *(npm, "install", "--no-audit", "--no-fund", "--silent", str(package)),
            *("typescript@5", "json-schema-to-typescript@15", "@tauri-apps/api@~2.8.0"),
        ],
        cwd=tmp_path,
        check=True,
    )
    json2ts = str(tmp_path / "node_modules" / ".bin" / "json2ts")
    for _ in range(2):  # it can run again
        anyio.run(lambda: commands.gen_ts(tmp_path / "client", json2ts))
    (tmp_path / "usage.ts").write_text(USAGE)
    tsc = str(tmp_path / "node_modules" / "typescript" / "bin" / "tsc")
    result = subprocess.run(
        [
            *(
                "node",
                tsc,
                "--noEmit",
                "--strict",
                "--skipLibCheck",
                "--target",
                "es2022",
            ),
            *("--module", "esnext", "--moduleResolution", "bundler", "usage.ts"),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout


def test_two_commands_with_one_name() -> None:
    with pytest.raises(ValueError, match="`get_it` and `getIt` would both be `getIt`"):
        _js_names(["get_it", "getIt"], to_camel)


def test_the_old_name_still_works(tmp_path: Path) -> None:
    with pytest.warns(DeprecationWarning, match="gen_ts"):
        old = Commands(tmp_path, experimental_gen_ts=False)
    with (
        pytest.warns(DeprecationWarning, match="gen_ts"),
        pytest.raises(RuntimeError, match="not recorded"),
    ):
        anyio.run(lambda: old.experimental_gen_ts(tmp_path, "json2ts"))
