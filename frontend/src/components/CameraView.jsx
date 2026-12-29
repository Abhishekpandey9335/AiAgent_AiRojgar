import { useEffect, useRef, useState } from "react";

const CDN = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14";
const MODEL = "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite";
const CHOICES = [["none", "No background"], ["blur", "Blur"], ["office", "Office blue"], ["studio", "Studio purple"], ["photo", "My photo"]];
const COLORS = { office: ["#dbeafe", "#64748b"], studio: ["#7c3aed", "#1e1b4b"] };
let loading;
let photo = null;

function loadSegmenter() {
  loading ||= (async () => {
    const vision = await import(/* @vite-ignore */ `${CDN}/vision_bundle.mjs`);
    const files = await vision.FilesetResolver.forVisionTasks(`${CDN}/wasm`);
    return vision.ImageSegmenter.createFromOptions(files, {
      baseOptions: { modelAssetPath: MODEL }, runningMode: "VIDEO", outputConfidenceMasks: true,
    });
  })().catch((e) => { loading = null; throw e; });
  return loading;
}

function paint(ctx, video, mask, person, choice, w, h) {
  ctx.clearRect(0, 0, w, h);
  if (choice === "blur") {
    ctx.filter = "blur(12px)";
    ctx.drawImage(video, 0, 0, w, h);
    ctx.filter = "none";
  } else if (choice === "photo" && photo) {
    const scale = Math.max(w / photo.width, h / photo.height);
    ctx.save();
    ctx.translate(w, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(photo, (w - photo.width * scale) / 2, (h - photo.height * scale) / 2, photo.width * scale, photo.height * scale);
    ctx.restore();
  } else {
    const fill = ctx.createLinearGradient(0, 0, 0, h);
    (COLORS[choice] || COLORS.office).forEach((color, i) => fill.addColorStop(i, color));
    ctx.fillStyle = fill;
    ctx.fillRect(0, 0, w, h);
  }
  const p = person.getContext("2d");
  p.globalCompositeOperation = "source-over";
  p.clearRect(0, 0, w, h);
  p.drawImage(video, 0, 0, w, h);
  p.globalCompositeOperation = "destination-in";
  p.drawImage(mask, 0, 0, w, h);
  ctx.drawImage(person, 0, 0);
}

export default function CameraView({ camera }) {
  const canvas = useRef(null);
  const [choice, setChoice] = useState(() => localStorage.getItem("airojgar_camera_bg") || "none");
  const [ready, setReady] = useState(false);
  const [version, setVersion] = useState(0);
  const [note, setNote] = useState("");

  useEffect(() => {
    setReady(false);
    setNote("");
    if (!camera.on || choice === "none" || (choice === "photo" && !photo)) return undefined;
    let frame;
    let stopped = false;
    const mask = document.createElement("canvas");
    const person = document.createElement("canvas");
    setNote("Loading background…");
    loadSegmenter().then((segmenter) => {
      const draw = () => {
        if (stopped) return;
        const video = camera.video.current;
        const out = canvas.current;
        if (video?.videoWidth && out) {
          const w = video.videoWidth, h = video.videoHeight;
          if (out.width !== w) { out.width = person.width = w; out.height = person.height = h; }
          segmenter.segmentForVideo(video, performance.now(), (result) => {
            const m = result.confidenceMasks[0];
            const values = m.getAsFloat32Array();
            mask.width = m.width;
            mask.height = m.height;
            const pixels = new ImageData(m.width, m.height);
            for (let i = 0; i < values.length; i++) pixels.data[i * 4 + 3] = values[i] * 255;
            mask.getContext("2d").putImageData(pixels, 0, 0);
            paint(out.getContext("2d"), video, mask, person, choice, w, h);
          });
          setReady(true);
          setNote("");
        }
        frame = requestAnimationFrame(draw);
      };
      draw();
    }).catch(() => !stopped && setNote("Background could not load. Check your internet."));
    return () => { stopped = true; cancelAnimationFrame(frame); };
  }, [camera.on, camera.video, choice, version]);

  function pick(value) {
    setChoice(value);
    localStorage.setItem("airojgar_camera_bg", value);
  }

  function upload(e) {
    const file = e.target.files[0];
    if (!file) return;
    const image = new Image();
    image.onload = () => { photo = image; setVersion((v) => v + 1); };
    image.src = URL.createObjectURL(file);
  }

  return (
    <>
      <video ref={camera.video} autoPlay playsInline muted hidden={!camera.on} />
      {camera.on && <canvas ref={canvas} className="bg-canvas" hidden={!ready} />}
      <div className="bg-pick">
        <select value={choice} aria-label="Camera background" onChange={(e) => pick(e.target.value)}>
          {CHOICES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        {choice === "photo" && <label>Choose photo<input type="file" accept="image/*" hidden onChange={upload} /></label>}
        {note && <small>{note}</small>}
      </div>
    </>
  );
}
