import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { processImage } from '../services/api'

export const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const MAX_SIZE = 10 * 1024 * 1024
const MAX_HISTORY = 20 // mỗi bước giữ một Blob trong RAM, nên giới hạn số bước hoàn tác
const EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp' }

// Bọc Blob kèm object URL để hiển thị trong <img>.
const toImage = (blob) => ({ blob, url: URL.createObjectURL(blob) })

// Tên bước trong bảng lịch sử: tên công cụ + giá trị tham số (bỏ cờ true/false cho gọn).
const STEP_NAMES = {
  '/resize': 'Resize', '/crop': 'Cắt', '/rotate': 'Xoay', '/flip': 'Lật', '/brightness': 'Độ sáng',
  '/contrast': 'Tương phản', '/saturation': 'Bão hòa', '/gamma': 'Gamma', '/grayscale': 'Đen trắng',
  '/sepia': 'Sepia', '/invert': 'Âm bản', '/blur': 'Làm mờ', '/sharpen': 'Làm nét', '/median': 'Khử nhiễu',
  '/edge': 'Tách biên', '/morphology': 'Hình thái', '/equalize': 'Cân bằng histogram', '/threshold': 'Nhị phân',
  '/watermark': 'Watermark', '/convert': 'Định dạng',
}
const describe = (endpoint, params) =>
  [STEP_NAMES[endpoint] ?? endpoint, ...Object.values(params).filter((v) => typeof v !== 'boolean' && v !== '')].join(' ')

/**
 * Quản lý trạng thái chỉnh sửa. Lịch sử là danh sách bước { blob, label, endpoint, adjust },
 * index trỏ tới bước đang xem; Undo/Redo/nhảy bước chỉ là đổi index.
 */
export default function useImageEditor() {
  const [original, setOriginal] = useState(null) // { blob, url, name }
  const [current, setCurrent] = useState(null) // { blob, url } của history[index]
  const [loading, setLoading] = useState(false)
  const [history, setHistory] = useState([])
  const [index, setIndex] = useState(0)
  const [session, setSession] = useState(0) // tăng khi đổi ảnh/khôi phục -> các thanh kéo về mặc định

  // Giải phóng object URL cũ khi ảnh thay đổi để tránh rò rỉ bộ nhớ.
  useEffect(() => () => original && URL.revokeObjectURL(original.url), [original])
  useEffect(() => () => current && URL.revokeObjectURL(current.url), [current])

  function loadFile(file) {
    if (!file) return
    if (!ACCEPTED_TYPES.includes(file.type)) return toast.error('Chỉ hỗ trợ JPG, JPEG, PNG, WEBP.')
    if (file.size > MAX_SIZE) return toast.error('Ảnh vượt quá 10 MB.')
    setOriginal({ ...toImage(file), name: file.name.replace(/\.[^.]+$/, '') || 'image' })
    setCurrent(toImage(file))
    setHistory([{ blob: file, label: 'Ảnh gốc' }])
    setIndex(0)
    setSession((s) => s + 1)
    toast.success('Đã tải ảnh lên')
  }

  /**
   * Ảnh mà lần áp dụng endpoint này sẽ xử lý. adjust=true (thanh kéo, watermark): nếu bước đang
   * xem là lần chỉnh trước của cùng công cụ thì xử lý lại từ ảnh trước nó, để giá trị trên thanh
   * kéo là tuyệt đối (150% rồi 120% cho ra 120%, không phải 180%) và bước cũ được thay thế.
   */
  function sourceFor(endpoint, adjust = true) {
    const step = history[index]
    const replace = adjust && step?.adjust && step.endpoint === endpoint
    return { blob: replace ? history[index - 1].blob : current?.blob, replace }
  }

  /** Gửi ảnh tới backend; ảnh kết quả trở thành một bước mới trong lịch sử. */
  async function apply(endpoint, params = {}, successMsg = 'Đã áp dụng', adjust = false) {
    if (!current || loading) return
    const { blob, replace } = sourceFor(endpoint, adjust)
    setLoading(true)
    try {
      const result = await processImage(endpoint, blob, params)
      push({ blob: result, label: describe(endpoint, params), endpoint, adjust }, replace)
      toast.success(successMsg)
    } catch (err) {
      toast.error(err.message)
    } finally {
      setLoading(false)
    }
  }

  /** Thêm bước sau index (bỏ các bước đã hoàn tác), hoặc thay bước hiện tại. */
  function push(step, replace = false) {
    const kept = history.slice(0, replace ? index : index + 1)
    const next = [...kept, step].slice(-(MAX_HISTORY + 1))
    setHistory(next)
    setIndex(next.length - 1)
    setCurrent(toImage(step.blob))
  }

  function jumpTo(i) {
    if (loading || i === index || !history[i]) return
    setIndex(i)
    setCurrent(toImage(history[i].blob))
  }
  const undo = () => jumpTo(index - 1)
  const redo = () => jumpTo(index + 1)

  function reset() {
    push({ blob: original.blob, label: 'Khôi phục ảnh gốc' })
    setSession((s) => s + 1)
    toast('Đã khôi phục ảnh gốc', { icon: '↩️' })
  }

  function clear() {
    setOriginal(null)
    setCurrent(null)
    setHistory([])
    setIndex(0)
  }

  function download() {
    const a = document.createElement('a')
    a.href = current.url
    a.download = `${original.name}-edited.${EXT[current.blob.type] || 'png'}`
    a.click()
  }

  return {
    original, current, loading, session, history, index, loadFile, apply, sourceFor, reset, clear, download,
    undo, redo, jumpTo, canUndo: index > 0, canRedo: index < history.length - 1,
  }
}
