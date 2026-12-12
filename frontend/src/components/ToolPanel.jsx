import { FlipHorizontal2, FlipVertical2, RotateCcw, RotateCw } from 'lucide-react'
import { useEffect, useState } from 'react'
import Histogram from './Histogram'
import Slider from './Slider'
import { TOOLS } from './ToolBar'

const inputCls =
  'w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-sm outline-none focus:border-indigo-500'

// type="text" thay vì "number": bộ gõ tiếng Việt (Unikey, EVKey) làm ô type="number" không nhận phím số.
const numberField = { type: 'text', inputMode: 'numeric', maxLength: 5, className: inputCls }
const digits = (v) => v.replace(/\D/g, '')

function ApplyButton({ onClick, disabled, children = 'Áp dụng' }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className="w-full rounded-xl bg-gradient-to-r from-indigo-500 to-fuchsia-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-indigo-500/20 transition hover:brightness-110 disabled:opacity-50"
    >
      {children}
    </button>
  )
}

function OptionButton({ active, onClick, disabled, children }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`flex items-center justify-center gap-2 rounded-lg border px-3 py-2 text-sm transition disabled:opacity-50 ${
        active ? 'border-indigo-500 bg-indigo-500/15 text-white' : 'border-zinc-700 text-zinc-300 hover:border-zinc-500'
      }`}
    >
      {children}
    </button>
  )
}

// ---------- Từng công cụ ----------

function ResizePanel({ apply, loading, size }) {
  const [w, setW] = useState(size?.w ?? '')
  const [h, setH] = useState(size?.h ?? '')
  const [keep, setKeep] = useState(true)
  const ratio = size ? size.w / size.h : 1

  // Khi giữ tỉ lệ, sửa một chiều thì tự tính chiều còn lại.
  const changeW = (v) => {
    setW(v)
    if (keep && v) setH(Math.max(1, Math.round(v / ratio)))
  }
  const changeH = (v) => {
    setH(v)
    if (keep && v) setW(Math.max(1, Math.round(v * ratio)))
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <label className="space-y-1 text-sm text-zinc-300">
          Width (px)
          <input {...numberField} value={w} onChange={(e) => changeW(digits(e.target.value))} />
        </label>
        <label className="space-y-1 text-sm text-zinc-300">
          Height (px)
          <input {...numberField} value={h} onChange={(e) => changeH(digits(e.target.value))} />
        </label>
      </div>
      <label className="flex items-center gap-2 text-sm text-zinc-300">
        <input type="checkbox" checked={keep} onChange={(e) => setKeep(e.target.checked)} className="size-4 accent-indigo-500" />
        Giữ tỉ lệ khung hình
      </label>
      <ApplyButton disabled={loading || (!w && !h)} onClick={() => apply('/resize', { width: w, height: h, keep_ratio: keep })} />
    </div>
  )
}

function CropPanel({ apply, loading, crop }) {
  return (
    <div className="space-y-4">
      <p className="text-sm text-zinc-400">Kéo chuột trên ảnh bên phải để chọn vùng cần cắt.</p>
      {crop && (
        <dl className="grid grid-cols-2 gap-2 rounded-lg bg-zinc-950 p-3 font-mono text-xs text-zinc-300">
          <dt>X, Y</dt>
          <dd>{crop.x}, {crop.y}</dd>
          <dt>Kích thước</dt>
          <dd>{crop.width}×{crop.height}</dd>
        </dl>
      )}
      <ApplyButton disabled={loading || !crop} onClick={() => apply('/crop', crop, 'Đã cắt ảnh')}>
        Cắt ảnh
      </ApplyButton>
    </div>
  )
}

function RotatePanel({ apply, loading }) {
  const [angle, setAngle] = useState(45)
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-2">
        {[90, 180, 270].map((a) => (
          <OptionButton key={a} disabled={loading} onClick={() => apply('/rotate', { angle: a })}>
            <RotateCw className="size-4" /> {a}°
          </OptionButton>
        ))}
      </div>
      <Slider label="Góc tùy ý" value={angle} onChange={setAngle} min={-180} max={180} unit="°" />
      <ApplyButton disabled={loading} onClick={() => apply('/rotate', { angle })}>
        Xoay {angle}°
      </ApplyButton>
      <p className="flex items-center gap-1 text-xs text-zinc-500">
        <RotateCcw className="size-3" /> Góc âm = xoay ngược chiều kim đồng hồ
      </p>
    </div>
  )
}

function FlipPanel({ apply, loading }) {
  return (
    <div className="grid grid-cols-2 gap-2">
      <OptionButton disabled={loading} onClick={() => apply('/flip', { direction: 'horizontal' })}>
        <FlipHorizontal2 className="size-4" /> Ngang
      </OptionButton>
      <OptionButton disabled={loading} onClick={() => apply('/flip', { direction: 'vertical' })}>
        <FlipVertical2 className="size-4" /> Dọc
      </OptionButton>
    </div>
  )
}

/**
 * Dùng chung cho các công cụ chỉ có một thanh kéo. cssFilter (nếu có): khi kéo, ảnh sau xử lý
 * được xem trước ngay bằng CSS filter trên trình duyệt; bấm Áp dụng mới gửi lên máy chủ.
 */
function SliderPanel({ apply, loading, endpoint, param, label, min, max, step, initial, unit, cssFilter, onPreview }) {
  const [value, setValue] = useState(initial)
  useEffect(() => {
    if (!cssFilter) return
    onPreview(value === initial ? null : { endpoint, filter: cssFilter(value) })
  }, [value]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => cssFilter && onPreview(null), []) // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="space-y-4">
      <Slider label={label} value={value} onChange={setValue} min={min} max={max} step={step} unit={unit} />
      <ApplyButton disabled={loading} onClick={() => apply(endpoint, { [param]: value }, undefined, true)} />
    </div>
  )
}

/** Công cụ không có tham số: một dòng mô tả và một nút. */
function OneClickPanel({ apply, loading, endpoint, note, action, done }) {
  return (
    <div className="space-y-4">
      <p className="text-sm text-zinc-400">{note}</p>
      <ApplyButton disabled={loading} onClick={() => apply(endpoint, {}, done)}>
        {action}
      </ApplyButton>
    </div>
  )
}

const MORPH_OPS = [
  ['erode', 'Co (erode)', 'Lấy giá trị nhỏ nhất trong cửa sổ: vùng sáng co lại, chi tiết sáng mảnh biến mất.'],
  ['dilate', 'Giãn (dilate)', 'Lấy giá trị lớn nhất trong cửa sổ: vùng sáng nở ra, lỗ tối nhỏ bị lấp.'],
  ['open', 'Mở (open)', 'Co rồi giãn: xóa các đốm sáng nhỏ nhưng giữ kích thước vật lớn.'],
  ['close', 'Đóng (close)', 'Giãn rồi co: lấp các lỗ và khe tối nhỏ bên trong vật.'],
]

function MorphologyPanel({ apply, loading }) {
  const [operation, setOperation] = useState('erode')
  const [size, setSize] = useState(3)
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-2">
        {MORPH_OPS.map(([value, label]) => (
          <OptionButton key={value} active={operation === value} onClick={() => setOperation(value)}>
            {label}
          </OptionButton>
        ))}
      </div>
      <p className="text-sm text-zinc-400">{MORPH_OPS.find(([v]) => v === operation)[2]}</p>
      <Slider label="Kích thước phần tử cấu trúc" value={size} onChange={setSize} min={2} max={31} unit="px" />
      <ApplyButton disabled={loading} onClick={() => apply('/morphology', { operation, size }, 'Đã áp dụng phép hình thái', true)} />
    </div>
  )
}

function EqualizePanel({ apply, loading, imageUrl }) {
  return (
    <div className="space-y-4">
      <Histogram url={imageUrl} />
      <p className="text-sm text-zinc-400">
        Cân bằng trên kênh độ sáng để trải đều histogram. CLAHE cân bằng theo từng vùng nhỏ nên ít bị cháy sáng hơn.
      </p>
      <div className="grid grid-cols-2 gap-2">
        <OptionButton disabled={loading} onClick={() => apply('/equalize', { method: 'global' }, 'Đã cân bằng histogram', true)}>
          Toàn cục
        </OptionButton>
        <OptionButton disabled={loading} onClick={() => apply('/equalize', { method: 'clahe' }, 'Đã cân bằng histogram (CLAHE)', true)}>
          CLAHE
        </OptionButton>
      </div>
    </div>
  )
}

function EdgePanel({ apply, loading }) {
  const [method, setMethod] = useState('canny')
  const [low, setLow] = useState(100)
  const [high, setHigh] = useState(200)
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-2">
        <OptionButton active={method === 'canny'} onClick={() => setMethod('canny')}>Canny</OptionButton>
        <OptionButton active={method === 'sobel'} onClick={() => setMethod('sobel')}>Sobel</OptionButton>
      </div>
      {method === 'canny' ? (
        <>
          <Slider label="Ngưỡng dưới" value={low} onChange={setLow} min={0} max={255} />
          <Slider label="Ngưỡng trên" value={high} onChange={setHigh} min={0} max={255} />
          {low >= high && <p className="text-xs text-amber-400">Ngưỡng dưới phải nhỏ hơn ngưỡng trên.</p>}
        </>
      ) : (
        <p className="text-sm text-zinc-400">Độ lớn gradient |G| = √(Gx² + Gy²) với kernel Sobel 3×3.</p>
      )}
      <ApplyButton
        disabled={loading || (method === 'canny' && low >= high)}
        onClick={() => apply('/edge', { method, low, high }, 'Đã tách biên', true)}
      />
    </div>
  )
}

function ThresholdPanel({ apply, loading }) {
  const [value, setValue] = useState(127)
  const [otsu, setOtsu] = useState(false)
  return (
    <div className="space-y-4">
      <div className={otsu ? 'pointer-events-none opacity-40' : undefined}>
        <Slider label="Ngưỡng T" value={value} onChange={setValue} min={0} max={255} />
      </div>
      <label className="flex items-center gap-2 text-sm text-zinc-300">
        <input type="checkbox" checked={otsu} onChange={(e) => setOtsu(e.target.checked)} className="size-4 accent-indigo-500" />
        Tự chọn ngưỡng (Otsu)
      </label>
      <ApplyButton disabled={loading} onClick={() => apply('/threshold', { value, otsu }, 'Đã nhị phân hoá', true)} />
    </div>
  )
}

const POSITIONS = [
  ['top-left', 'Trên trái'],
  ['top-right', 'Trên phải'],
  ['center', 'Giữa'],
  ['bottom-left', 'Dưới trái'],
  ['bottom-right', 'Dưới phải'],
]

function WatermarkPanel({ apply, loading }) {
  const [text, setText] = useState('© PhotoLab')
  const [color, setColor] = useState('#ffffff')
  const [position, setPosition] = useState('bottom-right')
  const [size, setSize] = useState(48)
  const [opacity, setOpacity] = useState(70)
  return (
    <div className="space-y-4">
      <label className="block space-y-1 text-sm text-zinc-300">
        Nội dung
        <input value={text} maxLength={100} onChange={(e) => setText(e.target.value)} className={inputCls} />
      </label>
      <label className="flex items-center justify-between text-sm text-zinc-300">
        Màu chữ
        <span className="flex items-center gap-2 font-mono text-xs">
          {color}
          <input type="color" value={color} onChange={(e) => setColor(e.target.value)} className="h-8 w-12 cursor-pointer rounded bg-transparent" />
        </span>
      </label>
      <div className="space-y-1 text-sm text-zinc-300">
        Vị trí
        <div className="grid grid-cols-3 gap-2">
          {POSITIONS.map(([value, label]) => (
            <OptionButton key={value} active={position === value} onClick={() => setPosition(value)}>
              {label}
            </OptionButton>
          ))}
        </div>
      </div>
      <Slider label="Cỡ chữ" value={size} onChange={setSize} min={8} max={300} unit="px" />
      <Slider label="Độ đậm" value={opacity} onChange={setOpacity} min={0} max={100} unit="%" />
      <ApplyButton
        disabled={loading || !text.trim()}
        onClick={() => apply('/watermark', { text, color, position, size, opacity }, 'Đã chèn watermark', true)}
      />
    </div>
  )
}

function ConvertPanel({ apply, loading, currentType }) {
  return (
    <div className="space-y-3">
      <p className="text-sm text-zinc-400">Định dạng hiện tại: {currentType.replace('image/', '').toUpperCase()}</p>
      <div className="grid grid-cols-2 gap-2">
        {['png', 'jpg', 'jpeg', 'webp'].map((f) => (
          <OptionButton key={f} disabled={loading} onClick={() => apply('/convert', { format: f }, `Đã chuyển sang ${f.toUpperCase()}`)}>
            {f.toUpperCase()}
          </OptionButton>
        ))}
      </div>
    </div>
  )
}

/** Bảng điều khiển của công cụ đang chọn. */
export default function ToolPanel({ tool, ...props }) {
  const { label: title, icon: Icon } = TOOLS.find((t) => t.id === tool)
  const panels = {
    resize: <ResizePanel {...props} />,
    crop: <CropPanel {...props} />,
    rotate: <RotatePanel {...props} />,
    flip: <FlipPanel {...props} />,
    brightness: <SliderPanel {...props} endpoint="/brightness" param="value" label="Độ sáng" min={0} max={200} initial={100} unit="%" cssFilter={(v) => `brightness(${v}%)`} />,
    contrast: <SliderPanel {...props} endpoint="/contrast" param="value" label="Độ tương phản" min={0} max={200} initial={100} unit="%" cssFilter={(v) => `contrast(${v}%)`} />,
    saturation: <SliderPanel {...props} endpoint="/saturation" param="value" label="Độ bão hòa" min={0} max={200} initial={100} unit="%" cssFilter={(v) => `saturate(${v}%)`} />,
    gamma: <SliderPanel {...props} endpoint="/gamma" param="value" label="Gamma (>1 làm sáng vùng tối)" min={0.1} max={5} step={0.1} initial={1} />,
    sepia: <OneClickPanel {...props} endpoint="/sepia" note="Tông nâu của ảnh cũ: mỗi kênh mới là tổ hợp tuyến tính của R, G, B." action="Áp dụng sepia" done="Đã chuyển sang tông sepia" />,
    invert: <OneClickPanel {...props} endpoint="/invert" note="Âm bản: mỗi kênh màu g = 255 − f, giữ nguyên độ trong suốt." action="Tạo âm bản" done="Đã tạo âm bản" />,
    morphology: <MorphologyPanel {...props} />,
    blur: <SliderPanel {...props} endpoint="/blur" param="radius" label="Bán kính (radius)" min={1} max={50} initial={5} unit="px" />,
    sharpen: <SliderPanel {...props} endpoint="/sharpen" param="strength" label="Cường độ" min={0.1} max={3} step={0.1} initial={1} />,
    median: <SliderPanel {...props} endpoint="/median" param="radius" label="Bán kính cửa sổ" min={1} max={10} initial={1} unit="px" />,
    grayscale: <OneClickPanel {...props} endpoint="/grayscale" note="Chuyển ảnh sang thang xám: Y = 0.299R + 0.587G + 0.114B." action="Chuyển đen trắng" done="Đã chuyển sang đen trắng" />,
    equalize: <EqualizePanel {...props} />,
    edge: <EdgePanel {...props} />,
    threshold: <ThresholdPanel {...props} />,
    watermark: <WatermarkPanel {...props} />,
    convert: <ConvertPanel {...props} />,
  }
  return (
    <section className="space-y-4 rounded-2xl border border-white/5 bg-zinc-900/60 p-5 backdrop-blur">
      <h2 className="flex items-center gap-2 font-semibold">
        <Icon className="size-4 text-indigo-400" />
        {title}
      </h2>
      {/* key: đổi công cụ, đổi ảnh hoặc khôi phục thì bảng điều khiển về mặc định;
          áp dụng xong thì giữ nguyên giá trị người dùng đã chỉnh. !!size: chờ biết kích thước ảnh cho Resize */}
      <div key={`${tool}|${props.session}|${!!props.size}`}>{panels[tool]}</div>
    </section>
  )
}
