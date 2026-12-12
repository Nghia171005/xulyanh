import { Clipboard, Columns2, Download, ImagePlus, Redo2, RotateCcw, SquareSplitHorizontal, Undo2, Wand2 } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import ReactCrop from 'react-image-crop'
import CompareView from '../components/CompareView'
import HistoryPanel from '../components/HistoryPanel'
import ImagePreview from '../components/ImagePreview'
import ToolBar, { TOOLS } from '../components/ToolBar'
import ToolPanel from '../components/ToolPanel'
import UploadZone from '../components/UploadZone'
import useImageEditor from '../hooks/useImageEditor'
import useImageSize from '../hooks/useImageSize'

const GROUPS = Object.entries(Object.groupBy(TOOLS, (t) => t.group))

/** Trang chính: Upload -> Ảnh gốc / Thanh công cụ / Ảnh sau xử lý -> Download. */
export default function EditorPage() {
  const editor = useImageEditor()
  const { original, current, loading } = editor
  const [tool, setTool] = useState('resize')
  const [view, setView] = useState('split') // 'split': hai khung cạnh nhau, 'compare': thanh kéo so sánh
  const [cropSel, setCropSel] = useState() // vùng chọn hiển thị (theo %)
  const [preview, setPreview] = useState(null) // { endpoint, filter } khi đang kéo thanh trượt
  const currentSize = useImageSize(current?.url)

  // Xem trước phải lọc trên đúng ảnh mà lần áp dụng sẽ xử lý (ảnh trước lần chỉnh cùng công cụ).
  const previewBlob = preview ? editor.sourceFor(preview.endpoint).blob : null
  const previewUrl = useMemo(() => previewBlob && URL.createObjectURL(previewBlob), [previewBlob])
  useEffect(() => () => previewUrl && URL.revokeObjectURL(previewUrl), [previewUrl])
  const shown = preview ? { url: previewUrl, filter: preview.filter } : { url: current?.url }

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

  // Ctrl+V: dán ảnh từ clipboard (ảnh chụp màn hình, ảnh copy từ web) làm ảnh mới.
  useEffect(() => {
    function onPaste(e) {
      if (['text', 'textarea'].includes(e.target.type)) return
      const file = [...e.clipboardData.files].find((f) => f.type.startsWith('image/'))
      if (file) editor.loadFile(new File([file], file.name || 'clipboard.png', { type: file.type }))
    }
    window.addEventListener('paste', onPaste)
    return () => window.removeEventListener('paste', onPaste)
  })

  async function apply(endpoint, params, msg, adjust) {
    await editor.apply(endpoint, params, msg, adjust)
    setCropSel(undefined)
    setPreview(null)
  }

  const afterContent =
    tool === 'crop' ? (
      <ReactCrop crop={cropSel} onChange={(_, percent) => setCropSel(percent)}>
        <img src={current?.url} alt="Ảnh sau xử lý" className="max-h-[65vh] max-w-full object-contain" />
      </ReactCrop>
    ) : (
      <img src={shown.url} alt="Ảnh sau xử lý" style={{ filter: shown.filter }} className="max-h-[65vh] max-w-full object-contain" />
    )

  return (
    <div className="relative min-h-screen overflow-x-clip">
      {/* Quầng sáng nền */}
      <div aria-hidden className="pointer-events-none absolute -top-40 left-1/2 -z-10 h-96 w-[60rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-indigo-600/25 via-fuchsia-600/20 to-sky-500/20 blur-3xl" />

      <header className="sticky top-0 z-20 border-b border-white/5 bg-zinc-950/70 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1500px] items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-2.5">
            <span className="grid size-9 place-items-center rounded-xl bg-gradient-to-br from-indigo-500 to-fuchsia-500 shadow-lg shadow-indigo-500/30">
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
                title="Tải về (Ctrl+S)"
                className="flex items-center gap-2 rounded-xl bg-white px-4 py-2 text-sm font-semibold text-zinc-900 transition hover:bg-zinc-200 disabled:opacity-50"
              >
                <Download className="size-4" />
                <span className="hidden sm:inline">Tải về</span>
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-[1500px] px-4 py-8">
        {!current ? (
          <section className="mx-auto max-w-4xl space-y-10 pt-6 text-center">
            <div className="space-y-4">
              <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-zinc-300">
                {TOOLS.length} công cụ xử lý ảnh · không cần cài đặt
              </span>
              <h1 className="bg-gradient-to-r from-white via-indigo-200 to-fuchsia-300 bg-clip-text text-4xl font-bold tracking-tight text-transparent sm:text-6xl">
                Chỉnh sửa ảnh ngay trên trình duyệt
              </h1>
              <p className="mx-auto max-w-xl text-zinc-400">
                Tải ảnh lên, áp dụng các phép xử lý ảnh, so sánh trước và sau, quay lại bất kỳ bước nào và tải kết quả về máy.
              </p>
            </div>
            <UploadZone onFile={editor.loadFile} />
            <p className="flex items-center justify-center gap-2 text-sm text-zinc-500">
              <Clipboard className="size-4" /> Hoặc nhấn <kbd className="rounded border border-zinc-700 bg-zinc-900 px-1.5 font-mono text-xs">Ctrl+V</kbd> để dán ảnh
            </p>
            <div className="grid gap-3 text-left sm:grid-cols-2 lg:grid-cols-5">
              {GROUPS.map(([group, tools]) => (
                <div key={group} className="rounded-2xl border border-white/5 bg-zinc-900/60 p-4">
                  <h3 className="mb-3 text-sm font-semibold">{group}</h3>
                  <ul className="space-y-1.5">
                    {tools.map(({ id, label, icon: Icon }) => (
                      <li key={id} className="flex items-center gap-2 text-xs text-zinc-400">
                        <Icon className="size-3.5 text-indigo-400" /> {label}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </section>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[340px_1fr]">
            <aside className="space-y-4 lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:self-start lg:overflow-y-auto lg:pr-1">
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
                onPreview={setPreview}
              />
              <HistoryPanel history={editor.history} index={editor.index} onJump={editor.jumpTo} disabled={loading} />
            </aside>

            <div className="min-w-0 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div className="inline-flex rounded-xl border border-white/5 bg-zinc-900/60 p-1" role="group" aria-label="Chế độ xem">
                  <ViewButton active={view === 'split'} onClick={() => setView('split')} icon={Columns2} label="Cạnh nhau" />
                  <ViewButton active={view === 'compare'} onClick={() => setView('compare')} icon={SquareSplitHorizontal} label="So sánh" />
                </div>
                {preview && (
                  <span className="rounded-full bg-amber-500/15 px-3 py-1 text-xs text-amber-300">
                    Đang xem trước, bấm Áp dụng để xử lý thật
                  </span>
                )}
              </div>

              {view === 'compare' && tool !== 'crop' ? (
                <ImagePreview title="So sánh trước / sau" image={current} loading={loading}>
                  <CompareView before={original.url} after={shown.url} filter={shown.filter} />
                </ImagePreview>
              ) : (
                <div className={`grid gap-6 ${view === 'split' ? 'xl:grid-cols-2' : ''}`}>
                  {view === 'split' && <ImagePreview title="Ảnh gốc" image={original} />}
                  <ImagePreview title="Ảnh sau xử lý" image={current} loading={loading}>
                    {afterContent}
                  </ImagePreview>
                </div>
              )}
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
      className="flex items-center gap-2 rounded-xl border border-white/10 px-3 py-2 text-sm text-zinc-200 transition hover:bg-white/5 disabled:opacity-40"
    >
      <Icon className="size-4" />
      <span className="hidden sm:inline">{label}</span>
    </button>
  )
}

function ViewButton({ active, onClick, icon: Icon, label }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
        active ? 'bg-white/10 text-white' : 'text-zinc-400 hover:text-white'
      }`}
    >
      <Icon className="size-3.5" />
      {label}
    </button>
  )
}
