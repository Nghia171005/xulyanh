/** Thanh kéo có nhãn và giá trị hiện tại. */
export default function Slider({ label, value, onChange, min, max, step = 1, unit = '' }) {
  return (
    <label className="block space-y-2">
      <span className="flex justify-between text-sm">
        <span className="text-zinc-300">{label}</span>
        <span className="font-mono text-indigo-300">
          {value}
          {unit}
        </span>
      </span>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </label>
  )
}
