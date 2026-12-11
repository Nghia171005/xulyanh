import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { processImage } from '../services/api'

export const ACCEPTED_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const MAX_SIZE = 10 * 1024 * 1024
const MAX_HISTORY = 20 // mỗi bước giữ một Blob trong RAM, nên giới hạn số bước hoàn tác
const EXT = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp' }

// Bọc Blob kèm object URL để hiển thị trong <img>.
const toImage = (blob) => ({ blob, url: URL.createObjectURL(blob) })

/** Quản lý trạng thái chỉnh sửa: ảnh gốc, ảnh hiện tại, loading, áp dụng phép xử lý, tải về. */
export default function useImageEditor() {
  const [original, setOriginal] = useState(null) // { blob, url, name }
  const [current, setCurrent] = useState(null) // { blob, url }
  const [loading, setLoading] = useState(false)
  // Ảnh trước lần chỉnh gần nhất, để chỉnh lại thanh kéo thì thay kết quả cũ thay vì cộng dồn.
  const [base, setBase] = useState(null) // { endpoint, blob }
  const [session, setSession] = useState(0) // tăng khi đổi ảnh/khôi phục -> các thanh kéo về mặc định
  const [past, setPast] = useState([]) // Blob của các bước trước (Undo)
  const [future, setFuture] = useState([]) // Blob của các bước đã hoàn tác (Redo)

  // Giải phóng object URL cũ khi ảnh thay đổi để tránh rò rỉ bộ nhớ.
  useEffect(() => () => original && URL.revokeObjectURL(original.url), [original])
  useEffect(() => () => current && URL.revokeObjectURL(current.url), [current])

  function loadFile(file) {
    if (!file) return
    if (!ACCEPTED_TYPES.includes(file.type)) return toast.error('Chỉ hỗ trợ JPG, JPEG, PNG, WEBP.')
    if (file.size > MAX_SIZE) return toast.error('Ảnh vượt quá 10 MB.')
    setOriginal({ ...toImage(file), name: file.name.replace(/\.[^.]+$/, '') })
    setCurrent(toImage(file))
    setBase(null)
    setPast([])
    setFuture([])
    setSession((s) => s + 1)
    toast.success('Đã tải ảnh lên')
  }

  /**
   * Gửi ảnh tới backend; ảnh kết quả trở thành ảnh hiện tại (các phép xử lý cộng dồn).
   * adjust=true (thanh kéo, watermark): áp dụng lại cùng công cụ liên tiếp thì xử lý từ ảnh
   * trước lần chỉnh đó, nên giá trị trên thanh kéo là giá trị tuyệt đối, không nhân dồn.
   */
  async function apply(endpoint, params, successMsg = 'Đã áp dụng', adjust = false) {
    if (!current || loading) return
    const source = adjust && base?.endpoint === endpoint ? base.blob : current.blob
    setLoading(true)
    try {
      const result = await processImage(endpoint, source, params)
      commit(result)
      setBase(adjust ? { endpoint, blob: source } : null)
      toast.success(successMsg)
    } catch (err) {
      toast.error(err.message)
    } finally {
      setLoading(false)
    }
  }

  /** Đặt ảnh hiện tại mới và lưu ảnh cũ vào lịch sử để hoàn tác được. */
  function commit(blob) {
    setPast((p) => [...p, current.blob].slice(-MAX_HISTORY))
    setFuture([])
    setCurrent(toImage(blob))
  }

  // Undo/Redo: chuyển ảnh hiện tại sang ngăn xếp bên kia, lấy ảnh ở đỉnh ngăn xếp này ra.
  function step(from, setFrom, setTo) {
    if (!from.length || loading) return
    setTo((t) => [...t, current.blob])
    setFrom(from.slice(0, -1))
    setCurrent(toImage(from[from.length - 1]))
    setBase(null)
  }
  const undo = () => step(past, setPast, setFuture)
  const redo = () => step(future, setFuture, setPast)

  function reset() {
    commit(original.blob)
    setBase(null)
    setSession((s) => s + 1)
    toast('Đã khôi phục ảnh gốc', { icon: '↩️' })
  }

  function clear() {
    setOriginal(null)
    setCurrent(null)
    setBase(null)
    setPast([])
    setFuture([])
  }

  function download() {
    const a = document.createElement('a')
    a.href = current.url
    a.download = `${original.name}-edited.${EXT[current.blob.type] || 'png'}`
    a.click()
  }

  return {
    original, current, loading, session, loadFile, apply, reset, clear, download,
    undo, redo, canUndo: past.length > 0, canRedo: future.length > 0,
  }
}
