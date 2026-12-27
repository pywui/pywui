import { useEffect, useRef, useState } from "react";
import { isMobile } from "pywui";
import { setBars, setFullscreen, setOrientation } from "pywui/screen";
import { Bar, Icon } from "./ui";

type Props = { title: string; url: string; onClose: () => void };

/** A video over the whole page. The buttons are ours: change them as any HTML. */
export default function Theater({ title, url, onClose }: Props) {
  const video = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(false);
  const [position, setPosition] = useState(0);
  const [duration, setDuration] = useState<number | null>(null);
  const [full, setFull] = useState(false);
  const [error, setError] = useState("");
  const [touched, setTouched] = useState(0); // the last time the user did something
  const [away, setAway] = useState(false);

  // the buttons go away while it plays
  useEffect(() => {
    setAway(false);
    if (!playing) return;
    const timer = setTimeout(() => setAway(true), 3000);
    return () => clearTimeout(timer);
  }, [touched, playing]);

  // the bars of a phone, black like the page
  useEffect(() => {
    void setBars("#000000");
    return () => void setBars();
  }, []);

  // the whole screen: the bars of a phone, the frame of a window
  useEffect(() => {
    if (!full) return;
    void setFullscreen(true);
    const { videoWidth = 0, videoHeight = 0 } = video.current ?? {};
    if (isMobile() && videoWidth > videoHeight) void setOrientation("landscape");
    return () => {
      void setFullscreen(false);
      if (isMobile()) void setOrientation("auto");
    };
  }, [full]);

  const toggle = () => {
    if (video.current?.paused) void video.current.play();
    else video.current?.pause();
  };

  useEffect(() => {
    const keys = (e: KeyboardEvent) => {
      if (e.key === " ") toggle();
      else if (e.key === "f") setFull((on) => !on);
      else if (e.key === "Escape") onClose();
      else return;
      e.preventDefault();
      setTouched(Date.now());
    };
    addEventListener("keydown", keys);
    return () => removeEventListener("keydown", keys);
  }, [onClose]);

  return (
    <div className="theater" role="dialog" aria-label={title} onPointerMove={() => setTouched(Date.now())} onPointerDown={() => setTouched(Date.now())}>
      <video
        ref={video}
        src={url}
        autoPlay
        playsInline
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onTimeUpdate={(e) => setPosition(e.currentTarget.currentTime)}
        onDurationChange={(e) => setDuration(e.currentTarget.duration)}
        onError={(e) => setError(e.currentTarget.error?.message || "This video cannot be played here.")}
      />
      <div className={away ? "controls away" : "controls"}>
        <div className="line">
          <Icon name="close" label="Close" onClick={onClose} />
          <span className="title">{error || title}</span>
        </div>
        <div className="line">
          <Icon name={playing ? "pause" : "play"} label={playing ? "Pause" : "Play"} onClick={toggle} />
          <Bar
            position={position}
            duration={duration}
            onSeek={(place) => {
              if (video.current) video.current.currentTime = place;
              setPosition(place);
            }}
          />
          <Icon name="full" label="Whole screen" onClick={() => setFull(!full)} />
        </div>
      </div>
    </div>
  );
}
