import { useState } from "react";

const THEMES = [["purple", "#5b21d9"], ["blue", "#1d4ed8"], ["green", "#0f766e"], ["rose", "#be185d"], ["orange", "#c2410c"]];
const saved = () => localStorage.getItem("airojgar_theme") || "purple";
document.documentElement.dataset.theme = saved();

export default function ThemePicker() {
  const [theme, setTheme] = useState(saved);
  function pick(name) {
    setTheme(name);
    localStorage.setItem("airojgar_theme", name);
    document.documentElement.dataset.theme = name;
  }
  return (
    <div className="themes">
      <small>Theme</small>
      {THEMES.map(([name, color]) => (
        <button type="button" key={name} aria-label={`${name} theme`} aria-pressed={theme === name}
          style={{ background: color }} onClick={() => pick(name)} />
      ))}
    </div>
  );
}
