"use client"

import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Download, Share, Trash2, FileText, Image, Video, Music, Archive, File } from 'lucide-react'
import type { FileItem } from "../../types"

interface FileCardProps {
  file: FileItem
  onDownload: () => void
  onDelete?: () => void
  onShare?: () => void
}

export function FileCard({ file, onDownload, onDelete, onShare }: FileCardProps) {
  const getFileIcon = (mimeType: string) => {
    if (mimeType.startsWith("image/")) return Image
    if (mimeType.startsWith("video/")) return Video
    if (mimeType.startsWith("audio/")) return Music
    if (mimeType.includes("zip") || mimeType.includes("rar")) return Archive
    if (mimeType.includes("pdf") || mimeType.includes("document")) return FileText
    return File
  }

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return "0 Bytes"
    const k = 1024
    const sizes = ["Bytes", "KB", "MB", "GB"]
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i]
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString([], {
      year: "numeric",
      month: "short",
      day: "numeric",
    })
  }

  const FileIcon = getFileIcon(file.mime_type)

  return (
    <div className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg p-4 hover:shadow-md transition-shadow">
      <div className="flex items-center space-x-4">
        <div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center flex-shrink-0">
          <FileIcon className="w-6 h-6 text-white" />
        </div>

        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-slate-900 dark:text-white truncate">{file.filename}</h3>
          <div className="flex items-center space-x-4 mt-1">
            <span className="text-sm text-slate-600 dark:text-slate-400">{formatFileSize(file.file_size)}</span>
            <span className="text-sm text-slate-600 dark:text-slate-400">{formatDate(file.uploaded_at)}</span>
            {file.is_public && <Badge variant="secondary">Public</Badge>}
            {file.shared_with.length > 0 && (
              <Badge variant="outline">Shared with {file.shared_with.length}</Badge>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-1">Category: {file.category}</p>
        </div>

        <div className="flex items-center space-x-2">
          <Button variant="ghost" size="sm" onClick={onDownload}>
            <Download className="w-4 h-4" />
          </Button>
          {onShare && (
            <Button variant="ghost" size="sm" onClick={onShare}>
              <Share className="w-4 h-4" />
            </Button>
          )}
          {onDelete && (
            <Button variant="ghost" size="sm" onClick={onDelete} className="text-red-600 hover:text-red-700">
              <Trash2 className="w-4 h-4" />
            </Button>
          )}
        </div>
      </div>
    </div>
  )
}
