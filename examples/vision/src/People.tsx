import { useCallback, useEffect, useState, type FormEvent } from "react";
import * as api from "./client/apiClient";

export type Face = { id?: number; name: string };

type Props = { face: Face; onChange: () => void; onClose: () => void };

/** Gives a name to a face, and shows who is known. */
export default function People({ face, onChange, onClose }: Props) {
  const [names, setNames] = useState<string[]>([]);
  const [name, setName] = useState(face.name);
  const [problem, setProblem] = useState("");

  const refresh = useCallback(async () => setNames(await api.people()), []);
  useEffect(() => void refresh(), [refresh]);

  async function act(action: () => Promise<unknown>, after?: () => void) {
    setProblem("");
    try {
      await action();
      onChange();
      await refresh();
      after?.();
    } catch (reason) {
      setProblem(String(reason));
    }
  }

  function save(e: FormEvent) {
    e.preventDefault();
    const { id } = face;
    if (id !== undefined && name.trim()) void act(() => api.nameFace({ id, name: name.trim() }), onClose);
  }

  return (
    <section className="people" role="dialog" aria-label="People">
      {face.id === undefined ? (
        <h2>People</h2>
      ) : (
        <>
          <h2>Who is it?</h2>
          <form onSubmit={save}>
            <input value={name} onChange={(e) => setName(e.target.value)} aria-label="Name" maxLength={40} autoComplete="off" autoFocus />
            <button>Save</button>
          </form>
          <p>Ask first. The name and the measures of the face stay on this device; no picture is kept.</p>
        </>
      )}
      {problem && <p role="alert">{problem}</p>}
      {face.id === undefined && names.length === 0 && <p>Nobody yet. Point at a face, then give it a name.</p>}
      {face.id === undefined && names.length > 0 && (
        <ul>
          {names.map((known) => (
            <li key={known}>
              {known}
              <button onClick={() => act(() => api.forgetPerson({ name: known }))}>Forget</button>
            </li>
          ))}
        </ul>
      )}
      <div className="end">
        <button onClick={onClose}>Close</button>
      </div>
    </section>
  );
}
