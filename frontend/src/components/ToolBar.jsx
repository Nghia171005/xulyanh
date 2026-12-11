import {
  Binary,
  ChartColumn,
  Contrast,
  Crop,
  Droplets,
  Eraser,
  FileImage,
  FlipHorizontal2,
  RotateCw,
  ScanLine,
  Scaling,
  Sparkles,
  Stamp,
  Sun,
  SunMoon,
} from 'lucide-react'

export const TOOLS = [
  { id: 'resize', label: 'Resize', icon: Scaling },
  { id: 'crop', label: 'Cắt', icon: Crop },
  { id: 'rotate', label: 'Xoay', icon: RotateCw },
  { id: 'flip', label: 'Lật', icon: FlipHorizontal2 },
  { id: 'brightness', label: 'Độ sáng', icon: Sun },
  { id: 'contrast', label: 'Tương phản', icon: Contrast },
  { id: 'blur', label: 'Làm mờ', icon: Droplets },
  { id: 'sharpen', label: 'Làm nét', icon: Sparkles },
  { id: 'median', label: 'Khử nhiễu', icon: Eraser },
  { id: 'grayscale', label: 'Đen trắng', icon: SunMoon },
  { id: 'equalize', label: 'Histogram', icon: ChartColumn },
  { id: 'edge', label: 'Tách biên', icon: ScanLine },
  { id: 'threshold', label: 'Nhị phân', icon: Binary },
  { id: 'watermark', label: 'Watermark', icon: Stamp },
  { id: 'convert', label: 'Định dạng', icon: FileImage },
]

/** Lưới các nút chọn công cụ. */
export default function ToolBar({ active, onSelect }) {
  return (
    <nav className="grid grid-cols-4 gap-2 sm:grid-cols-6 lg:grid-cols-3" aria-label="Công cụ">
      {TOOLS.map(({ id, label, icon: Icon }) => (
        <button
          key={id}
          type="button"
          onClick={() => onSelect(id)}
          aria-pressed={active === id}
          className={`flex flex-col items-center gap-1.5 rounded-xl px-2 py-3 text-xs font-medium transition ${
            active === id
              ? 'bg-indigo-500 text-white shadow-lg shadow-indigo-500/25'
              : 'bg-zinc-800/60 text-zinc-300 hover:bg-zinc-800 hover:text-white'
          }`}
        >
          <Icon className="size-5" />
          {label}
        </button>
      ))}
    </nav>
  )
}
