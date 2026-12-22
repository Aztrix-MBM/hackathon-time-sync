import { useEffect, useState } from "react";

function parseEndTimeAsIst(endTime) {
  if (!endTime) return NaN;
  // SQLite may return naive ISO strings without offset; treat them as IST (+05:30).
  const hasOffset = /(?:Z|[+-]\d{2}:\d{2})$/i.test(endTime);
  return new Date(hasOffset ? endTime : `${endTime}+05:30`).getTime();
}

function formatRemaining(ms) {
  if (Number.isNaN(ms)) return "Invalid end time";
  if (ms <= 0) return "Hackathon Ended";

  const totalSeconds = Math.floor(ms / 1000);
  const days = Math.floor(totalSeconds / 86400);
  const hours = Math.floor((totalSeconds % 86400) / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;

  return `${days}d ${String(hours).padStart(2, "0")}h ${String(minutes).padStart(2, "0")}m ${String(seconds).padStart(2, "0")}s`;
}

export default function CountdownTimer({ endTime }) {
  const [remainingMs, setRemainingMs] = useState(() => parseEndTimeAsIst(endTime) - Date.now());

  useEffect(() => {
    const targetMs = parseEndTimeAsIst(endTime);
    setRemainingMs(targetMs - Date.now());

    const timer = setInterval(() => {
      setRemainingMs(targetMs - Date.now());
    }, 1000);

    return () => clearInterval(timer);
  }, [endTime]);

  const ended = !Number.isNaN(remainingMs) && remainingMs <= 0;

  return (
    <div className={`countdown-box ${ended ? "countdown-ended" : ""}`}>
      <span className="muted" style={{ fontSize: "0.75rem" }}>
        Time Left (IST)
      </span>
      <strong>{formatRemaining(remainingMs)}</strong>
    </div>
  );
}
