import { Download, ImagePlus, Redo2, RotateCcw, Undo2, Wand2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import ReactCrop from 'react-image-crop'
import ImagePreview from '../components/ImagePreview'
import ToolBar from '../components/ToolBar'
import ToolPanel from '../components/ToolPanel'
import UploadZone from '../components/UploadZone'
import useImageEditor from '../hooks/useImageEditor'
import useImageSize from '../hooks/useImageSize'

const FEATURES = ['Resize', 'Crop', 'Rotate', 'Flip', 'Brightness', 'Contrast', 'Blur', 'Sharpen', 'Median', 'Grayscale', 'Histogram', 'Canny', 'Otsu', 'Watermark', 'Convert', 'Undo/Redo']

/** Trang chính: Upload -> Ảnh gốc / Thanh công cụ / Ảnh sau xử lý -> Download. */
export default function EditorPage() {
  const editor = useImageEditor()
  const { original, current, loading } = editor
  const [tool, setTool] = useState('resize')
  const [cropSel, setCropSel] = useState() // vùng chọn hiển thị (theo %)
  const currentSize = useImageSize(current?.url)

  // Đổi vùng chọn % sang toạ độ pixel thật của ảnh để gửi lên backend.
  const cropPx =
    cropSel?.width && cropSel?.height && currentSize
      ? toPixels(cropSel, currentSize)
      : null

  // Phím tắt: Ctrl+Z hoàn tác, Ctrl+Y / Ctrl+Shift+Z làm lại, Ctrl+S tải về.
  useEffect(() => {
    if (!current) return
    function onKey(e) {
      if (!(e.ctrlKey || e.metaKey)) return
      // Trong ô nhập chữ thì để trình duyệt tự hoàn tác phần chữ đang gõ.
      if (['text', 'textarea'].includes(e.target.type)) return
      const k = e.key.toLowerCase()
      if (k === 'z' && !e.shiftKey) editor.undo()
      else if (k === 'y' || (k === 'z' && e.shiftKey)) editor.redo()
      else if (k === 's') editor.download()
      else return
      e.preventDefault()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  async function apply(endpoint, params, msg, adjust) {
    await editor.apply(endpoint, params, msg, adjust)
    setCropSel(undefined)
  }

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-zinc-800 bg-zinc-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-2.5">
            <span className="grid size-9 place-items-center rounded-xl bg-gradient-to-br from-indigo-500 to-fuchsia-500">
              <Wand2 className="size-5 text-white" />
            </span>
            <span className={`text-lg font-bold tracking-tight ${current ? 'hidden sm:inline' : ''}`}>PhotoLab</span>
          </div>
          {current && (
            <div className="flex items-center gap-1.5 sm:gap-2">
              <HeaderButton onClick={editor.clear} icon={ImagePlus} label="Ảnh mới" />
              <HeaderButton onClick={editor.undo} icon={Undo2} label="Hoàn tác" title="Hoàn tác (Ctrl+Z)" disabled={loading || !editor.canUndo} />
              <HeaderButton onClick={editor.redo} icon={Redo2} label="Làm lại" title="Làm lại (Ctrl+Y)" disabled={loading || !editor.canRedo} />
              <HeaderButton onClick={editor.reset} icon={RotateCcw} label="Khôi phục" disabled={loading} />
              <button
                type="button"
                onClick={editor.download}
                disabled={loading}
                className="flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-sm font-semibold text-zinc-900 transition hover:bg-zinc-200 disabled:opacity-50"
              >
                <Download className="size-4" />
                <span className="hidden sm:inline">Tải về</span>
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-8">
        {!current ? (
          <section className="mx-auto max-w-3xl space-y-8 text-center">
            <div className="space-y-3">
              <h1 className="bg-gradient-to-r from-white via-indigo-200 to-fuchsia-300 bg-clip-text text-4xl font-bold tracking-tight text-transparent sm:text-5xl">
                Chỉnh sửa ảnh ngay trên trình duyệt
              </h1>
              <p className="text-zinc-400">Tải ảnh lên, áp dụng các phép xử lý ảnh cơ bản, xem trước và tải kết quả về máy.</p>
            </div>
            <UploadZone onFile={editor.loadFile} />
            <ul className="flex flex-wrap justify-center gap-2">
              {FEATURES.map((f) => (
                <li key={f} className="rounded-full border border-zinc-800 bg-zinc-900 px-3 py-1 text-xs text-zinc-400">
                  {f}
                </li>
              ))}
            </ul>
          </section>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
            <aside className="space-y-4 lg:sticky lg:top-20 lg:self-start">
              <ToolBar active={tool} onSelect={setTool} />
              <ToolPanel
                tool={tool}
                apply={apply}
                loading={loading}
                size={currentSize}
                crop={cropPx}
                session={editor.session}
                currentType={current.blob.type}
                imageUrl={current.url}
              />
            </aside>

            <div className="grid min-w-0 gap-6 xl:grid-cols-2">
              <ImagePreview title="Ảnh gốc" image={original} />
              <ImagePreview title="Ảnh sau xử lý" image={current} loading={loading}>
                {tool === 'crop' ? (
                  <ReactCrop crop={cropSel} onChange={(_, percent) => setCropSel(percent)}>
                    <img src={current.url} alt="Ảnh sau xử lý" className="max-h-[60vh] max-w-full object-contain" />
                  </ReactCrop>
                ) : undefined}
              </ImagePreview>
            </div>
          </div>
        )}
      </main>
    </div>
  )
}

// Làm tròn rồi kẹp lại để vùng cắt không vượt biên ảnh do sai số làm tròn.
function toPixels(sel, { w, h }) {
  const x = Math.min(w - 1, Math.round((sel.x / 100) * w))
  const y = Math.min(h - 1, Math.round((sel.y / 100) * h))
  return {
    x,
    y,
    width: Math.max(1, Math.min(w - x, Math.round((sel.width / 100) * w))),
    height: Math.max(1, Math.min(h - y, Math.round((sel.height / 100) * h))),
  }
}

function HeaderButton({ onClick, icon: Icon, label, title = label, disabled }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      title={title}
      className="flex items-center gap-2 rounded-xl border border-zinc-700 px-3 py-2 text-sm text-zinc-200 transition hover:bg-zinc-800 disabled:opacity-50"
    >
      <Icon className="size-4" />
      <span className="hidden sm:inline">{label}</span>
    </button>
  )
}
