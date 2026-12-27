type IconProps = { name: string; label: string; big?: boolean; onClick: () => void };

export function Icon({ name, label, big, onClick }: IconProps) {
  return (
    <button className={big ? "round big" : "round"} aria-label={label} onClick={onClick}>
      <i className={`icon ${name}`} />
    </button>
  );
}

const clock = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

type BarProps = { position: number; duration: number | null; onSeek: (position: number) => void };

export function Bar({ position, duration, onSeek }: BarProps) {
  return (
    <div className="line">
      <time>{clock(position)}</time>
      <input
        className="place"
        type="range"
        aria-label="Position"
        max={duration ?? 0}
        step="any"
        value={position}
        disabled={!duration}
        onChange={(e) => onSeek(Number(e.target.value))}
      />
      <time>{duration ? clock(duration) : ""}</time>
    </div>
  );
}
