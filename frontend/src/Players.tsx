import { useRef } from "react";
import { time, videoFile } from "./api";

type Props = {
  suspectUrl: string;
  suspectName: string;
  refId: number;
  refStartMs: number;
  refTitle: string;
};

export function Players({ suspectUrl, suspectName, refId, refStartMs, refTitle }: Props) {
  const suspect = useRef<HTMLVideoElement>(null);
  const reference = useRef<HTMLVideoElement>(null);

  function playBoth() {
    const ref = reference.current;
    if (ref) ref.currentTime = Math.max(refStartMs, 0) / 1000;
    suspect.current?.play();
    ref?.play();
  }

  return (
    <section className="card players">
      <h2>Côte à côte</h2>
      <div className="players-grid">
        <figure>
          <video ref={suspect} src={suspectUrl} controls playsInline />
          <figcaption>Suspect · {suspectName}</figcaption>
        </figure>
        <figure>
          <video ref={reference} src={videoFile(refId)} controls playsInline />
          <figcaption>Référence · {refTitle}</figcaption>
        </figure>
      </div>
      <button className="corail" onClick={playBoth}>▶ Lire les deux</button>
      <p className="hint">
        La référence démarre au passage retrouvé, à {time(refStartMs)}.
      </p>
    </section>
  );
}
