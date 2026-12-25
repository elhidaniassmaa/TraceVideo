export function Mascot({ seeking }: { seeking: boolean }) {
  return (
    <svg
      className={`mascot${seeking ? " mascot--seeking" : ""}`}
      viewBox="0 0 120 120"
      width="72"
      height="72"
      role="img"
      aria-label="Mascotte loupe de TraceVideo"
    >
      <title>La petite méduse loupe</title>
      <g className="mascot-body">
        <path
          d="M30 52a26 22 0 0 1 52 0c0 8-10 12-26 12S30 60 30 52z"
          fill="var(--wave-deep)"
        />
        <path d="M30 52c8 6 20 9 26 9s18-3 26-9" fill="none" stroke="#fff" strokeOpacity=".5" strokeWidth="3" />
        <path d="M38 66c-2 8-6 12-9 14M52 68c-1 9-3 15-5 18M68 68c1 9 3 15 5 18M82 66c2 8 6 12 9 14"
          fill="none" stroke="var(--wave-deep)" strokeWidth="4" strokeLinecap="round" />
        <circle cx="50" cy="46" r="3" fill="#0b3a5b" />
        <circle cx="66" cy="46" r="3" fill="#0b3a5b" />
        <path d="M52 54c4 3 8 3 12 0" fill="none" stroke="#0b3a5b" strokeWidth="2" strokeLinecap="round" />
      </g>
      <g className="mascot-loupe">
        <circle cx="86" cy="84" r="16" fill="#eaf6fb" stroke="var(--corail)" strokeWidth="5" />
        <path d="M97 95l12 12" stroke="var(--corail)" strokeWidth="7" strokeLinecap="round" />
        <path d="M78 78a10 10 0 0 1 12-4" fill="none" stroke="#9ad0ea" strokeWidth="4" strokeLinecap="round" />
      </g>
    </svg>
  );
}
