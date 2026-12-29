import { useCallback, useEffect, useRef, useState } from "react";

// Camera preview only. The video stays on this computer: it is never recorded or uploaded.
export function useCamera() {
  const video = useRef(null);
  const stream = useRef(null);
  const wanted = useRef(false);
  const [on, setOn] = useState(false);
  const [error, setError] = useState("");

  const stop = useCallback(() => {
    wanted.current = false;
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    setOn(false);
  }, []);

  const start = useCallback(async () => {
    wanted.current = true;
    setError("");
    try {
      const media = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
      // The user may have closed the interview while the permission box was open.
      if (!wanted.current || stream.current) return media.getTracks().forEach((track) => track.stop());
      stream.current = media;
      setOn(true);
    } catch {
      setError("Camera is blocked or not found. You can continue without it.");
    }
  }, []);

  // The <video> element is replaced between screens, so attach the stream on every render.
  useEffect(() => {
    if (video.current && video.current.srcObject !== stream.current) video.current.srcObject = stream.current;
  });
  useEffect(() => stop, [stop]);

  return { video, on, error, start, stop };
}
