import {
  Binary,
  ChartColumn,
  CircleDashed,
  Coffee,
  Contrast,
  Crop,
  Droplets,
  Eraser,
  FileImage,
  FlipHorizontal2,
  Palette,
  RotateCw,
  ScanLine,
  Scaling,
  Shapes,
  Sparkles,
  Stamp,
  Sun,
  SunDim,
  SunMoon,
} from 'lucide-react'

export const TOOLS = [
  { id: 'resize', label: 'Resize', icon: Scaling, group: 'Hình học' },
  { id: 'crop', label: 'Cắt', icon: Crop, group: 'Hình học' },
  { id: 'rotate', label: 'Xoay', icon: RotateCw, group: 'Hình học' },
  { id: 'flip', label: 'Lật', icon: FlipHorizontal2, group: 'Hình học' },
  { id: 'brightness', label: 'Độ sáng', icon: Sun, group: 'Màu sắc' },
  { id: 'contrast', label: 'Tương phản', icon: Contrast, group: 'Màu sắc' },
  { id: 'saturation', label: 'Bão hòa', icon: Palette, group: 'Màu sắc' },
  { id: 'gamma', label: 'Gamma', icon: SunDim, group: 'Màu sắc' },
  { id: 'grayscale', label: 'Đen trắng', icon: SunMoon, group: 'Màu sắc' },
  { id: 'sepia', label: 'Sepia', icon: Coffee, group: 'Màu sắc' },
  { id: 'invert', label: 'Âm bản', icon: CircleDashed, group: 'Màu sắc' },
  { id: 'blur', label: 'Làm mờ', icon: Droplets, group: 'Bộ lọc' },
  { id: 'sharpen', label: 'Làm nét', icon: Sparkles, group: 'Bộ lọc' },
  { id: 'median', label: 'Khử nhiễu', icon: Eraser, group: 'Bộ lọc' },
  { id: 'edge', label: 'Tách biên', icon: ScanLine, group: 'Bộ lọc' },
  { id: 'morphology', label: 'Hình thái', icon: Shapes, group: 'Bộ lọc' },
  { id: 'equalize', label: 'Histogram', icon: ChartColumn, group: 'Phân tích' },
  { id: 'threshold', label: 'Nhị phân', icon: Binary, group: 'Phân tích' },
  { id: 'watermark', label: 'Watermark', icon: Stamp, group: 'Xuất ảnh' },
  { id: 'convert', label: 'Định dạng', icon: FileImage, group: 'Xuất ảnh' },
]

const GROUPS = [...new Set(TOOLS.map((t) => t.group))]

/** Các nút chọn công cụ, chia theo nhóm. */
export default function ToolBar({ active, onSelect }) {
  return (
    <nav className="space-y-3 rounded-2xl border border-white/5 bg-zinc-900/60 p-3 backdrop-blur" aria-label="Công cụ">
      {GROUPS.map((group) => (
        <div key={group} className="space-y-1.5">
          <h3 className="px-1 text-[11px] font-semibold tracking-wider text-zinc-500 uppercase">{group}</h3>
          <div className="grid grid-cols-4 gap-1.5 sm:grid-cols-7 lg:grid-cols-4">
            {TOOLS.filter((t) => t.group === group).map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                onClick={() => onSelect(id)}
                aria-pressed={active === id}
                title={label}
                className={`flex flex-col items-center gap-1 rounded-xl px-1 py-2.5 text-[11px] font-medium transition ${
                  active === id
                    ? 'bg-gradient-to-br from-indigo-500 to-fuchsia-500 text-white shadow-lg shadow-indigo-500/25'
                    : 'text-zinc-400 hover:bg-white/5 hover:text-white'
                }`}
              >
                <Icon className="size-[18px]" />
                <span className="w-full truncate">{label}</span>
              </button>
            ))}
          </div>
        </div>
      ))}
    </nav>
  )
}
