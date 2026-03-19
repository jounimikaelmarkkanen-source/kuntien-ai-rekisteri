import { useRef, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { attachmentsApi } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatDate } from '@/lib/utils'
import type { Attachment } from '@/types'
import {
  Paperclip,
  Upload,
  Trash2,
  Download,
  FileText,
  FileSpreadsheet,
  Image,
  Loader2,
  X,
} from 'lucide-react'

interface AttachmentsProps {
  entityType: 'system' | 'fria'
  entityId: string
}

const ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.xlsx', '.png', '.jpg', '.jpeg']
const ALLOWED_TYPES = [
  'application/pdf',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  'image/png',
  'image/jpeg',
]
const MAX_SIZE_BYTES = 10 * 1024 * 1024

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function FileIcon({ mime }: { mime: string }) {
  if (mime.startsWith('image/')) return <Image className="h-4 w-4 text-blue-500" />
  if (mime.includes('spreadsheet') || mime.includes('excel'))
    return <FileSpreadsheet className="h-4 w-4 text-green-600" />
  return <FileText className="h-4 w-4 text-red-500" />
}

export default function Attachments({ entityType, entityId }: AttachmentsProps) {
  const qc = useQueryClient()
  const { isAdmin } = useAuth()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [dragOver, setDragOver] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [uploadProgress, setUploadProgress] = useState<string | null>(null)

  const queryKey = ['attachments', entityType, entityId]

  const { data: attachments = [], isLoading } = useQuery({
    queryKey,
    queryFn: () => attachmentsApi.list(entityType, entityId),
    enabled: !!entityId,
  })

  const uploadMutation = useMutation({
    mutationFn: (file: File) => attachmentsApi.upload(entityType, entityId, file),
    onMutate: (file: File) => {
      setUploadProgress(`Ladataan: ${file.name}...`)
      setUploadError(null)
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey })
      setUploadProgress(null)
    },
    onError: (err: Error) => {
      setUploadProgress(null)
      // Yritetään parsita virheilmoitus JSON:sta
      try {
        const parsed = JSON.parse(err.message)
        setUploadError(parsed.detail ?? err.message)
      } catch {
        setUploadError(err.message)
      }
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => attachmentsApi.delete(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey })
    },
    onError: (err: Error) => {
      alert('Poisto epäonnistui: ' + err.message)
    },
  })

  function validateFile(file: File): string | null {
    if (!ALLOWED_TYPES.includes(file.type)) {
      const ext = '.' + file.name.split('.').pop()?.toLowerCase()
      if (!ALLOWED_EXTENSIONS.includes(ext)) {
        return `Tiedostotyyppi ei ole sallittu. Sallitut: PDF, DOCX, XLSX, PNG, JPG`
      }
    }
    if (file.size > MAX_SIZE_BYTES) {
      return `Tiedosto on liian suuri (${formatBytes(file.size)}). Enimmäiskoko on 10 MB.`
    }
    if (file.size === 0) {
      return 'Tiedosto on tyhjä'
    }
    return null
  }

  function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return
    const file = files[0]
    const error = validateFile(file)
    if (error) {
      setUploadError(error)
      return
    }
    setUploadError(null)
    uploadMutation.mutate(file)
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault()
    setDragOver(false)
    handleFiles(e.dataTransfer.files)
  }

  function handleDownload(attachment: Attachment) {
    const token = localStorage.getItem('air_token')
    const url = `/api/attachments/${attachment.id}`
    const a = document.createElement('a')
    a.href = url
    a.download = attachment.original_filename
    // Lisätään auth-otsikko fetch-lataukseen
    fetch(url, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
      .then((res) => res.blob())
      .then((blob) => {
        const objectUrl = URL.createObjectURL(blob)
        a.href = objectUrl
        a.click()
        URL.revokeObjectURL(objectUrl)
      })
      .catch(() => alert('Lataus epäonnistui'))
  }

  const isUploading = uploadMutation.isPending

  return (
    <div className="rounded-lg border p-4">
      <div className="mb-3 flex items-center gap-2">
        <Paperclip className="h-4 w-4 text-muted-foreground" />
        <h3 className="font-medium">Liitetiedostot</h3>
        {attachments.length > 0 && (
          <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">
            {attachments.length}
          </span>
        )}
      </div>

      {/* Latauskenttä */}
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragOver(true)
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => !isUploading && fileInputRef.current?.click()}
        className={`mb-3 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-4 py-6 transition-colors ${
          dragOver
            ? 'border-primary bg-primary/5'
            : 'border-border hover:border-primary/50 hover:bg-accent/50'
        } ${isUploading ? 'cursor-not-allowed opacity-60' : ''}`}
      >
        {isUploading ? (
          <div className="flex items-center gap-2">
            <Loader2 className="h-5 w-5 animate-spin text-primary" />
            <span className="text-sm text-muted-foreground">{uploadProgress}</span>
          </div>
        ) : (
          <>
            <Upload className="mb-2 h-6 w-6 text-muted-foreground" />
            <p className="text-sm text-muted-foreground">
              Raahaa tiedosto tähän tai <span className="text-primary underline">valitse tiedosto</span>
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              PDF, DOCX, XLSX, PNG, JPG &mdash; enintään 10 MB
            </p>
          </>
        )}
        <input
          ref={fileInputRef}
          type="file"
          className="hidden"
          accept={ALLOWED_EXTENSIONS.join(',')}
          onChange={(e) => handleFiles(e.target.files)}
          disabled={isUploading}
        />
      </div>

      {/* Virheviesti */}
      {uploadError && (
        <div className="mb-3 flex items-start gap-2 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          <X className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{uploadError}</span>
          <button
            onClick={() => setUploadError(null)}
            className="ml-auto text-red-400 hover:text-red-600"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Liitetiedostolista */}
      {isLoading ? (
        <p className="text-center text-sm text-muted-foreground">Ladataan...</p>
      ) : attachments.length === 0 ? (
        <p className="text-center text-sm text-muted-foreground">Ei liitetiedostoja</p>
      ) : (
        <ul className="divide-y">
          {attachments.map((att) => (
            <li key={att.id} className="flex items-center gap-3 py-2">
              <FileIcon mime={att.mime_type} />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">{att.original_filename}</p>
                <p className="text-xs text-muted-foreground">
                  {formatBytes(att.size)} &middot; {att.uploaded_by} &middot;{' '}
                  {formatDate(att.uploaded_at)}
                </p>
              </div>
              <div className="flex shrink-0 gap-1">
                <button
                  onClick={() => handleDownload(att)}
                  title="Lataa tiedosto"
                  className="rounded p-1 hover:bg-accent"
                >
                  <Download className="h-4 w-4 text-muted-foreground" />
                </button>
                {isAdmin && (
                  <button
                    onClick={() => {
                      if (confirm(`Poista liitetiedosto "${att.original_filename}"?`)) {
                        deleteMutation.mutate(att.id)
                      }
                    }}
                    disabled={deleteMutation.isPending}
                    title="Poista liitetiedosto"
                    className="rounded p-1 hover:bg-red-50"
                  >
                    {deleteMutation.isPending ? (
                      <Loader2 className="h-4 w-4 animate-spin text-red-400" />
                    ) : (
                      <Trash2 className="h-4 w-4 text-red-400" />
                    )}
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
