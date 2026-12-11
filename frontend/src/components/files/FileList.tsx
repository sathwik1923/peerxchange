"use client"

import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Badge } from "@/components/ui/badge"
import { Upload, Download, Share, Trash2, FileText, Image, Video, Music, Archive, Eye } from 'lucide-react'
import { useApp } from "../../context/AppContext"
import { apiService } from "../../services/api"
import { FileUpload } from "./FileUpload"
import { FileCard } from "./FileCard"

interface FileListProps {
  searchQuery: string
}

export function FileList({ searchQuery }: FileListProps) {
  const { state, dispatch } = useApp()
  const [activeTab, setActiveTab] = useState("my-files")
  const [loading, setLoading] = useState(false)
  const [showUpload, setShowUpload] = useState(false)

  useEffect(() => {
    loadFiles()
  }, [activeTab])

  const loadFiles = async () => {
    setLoading(true)
    try {
      if (activeTab === "my-files") {
        const files = await apiService.getMyFiles()
        dispatch({ type: "SET_MY_FILES", payload: files })
      } else {
        const files = await apiService.getSharedFiles()
        dispatch({ type: "SET_SHARED_FILES", payload: files })
      }
    } catch (error) {
      console.error("Failed to load files:", error)
    } finally {
      setLoading(false)
    }
  }

  const handleFileUpload = async (file: File, isPublic: boolean, sharedWith: string[]) => {
    try {
      await apiService.uploadFile(file, isPublic, sharedWith)
      await loadFiles()
      setShowUpload(false)
    } catch (error) {
      console.error("Failed to upload file:", error)
    }
  }

  const handleDownload = async (fileId: string, filename: string) => {
    try {
      const blob = await apiService.downloadFile(fileId)
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = filename
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error("Failed to download file:", error)
    }
  }

  const handleDelete = async (fileId: string) => {
    try {
      await apiService.deleteFile(fileId)
      await loadFiles()
    } catch (error) {
      console.error("Failed to delete file:", error)
    }
  }

  const files = activeTab === "my-files" ? state.files.myFiles : state.files.sharedFiles
  const filteredFiles = files.filter((file) => file.filename.toLowerCase().includes(searchQuery.toLowerCase()))

  if (showUpload) {
    return <FileUpload onClose={() => setShowUpload(false)} onUpload={handleFileUpload} />
  }

  return (
    <div className="h-full flex flex-col">
      <div className="p-4 border-b border-slate-200 dark:border-slate-700">
        <Button
          onClick={() => setShowUpload(true)}
          className="w-full mb-4 bg-gradient-to-r from-green-500 to-blue-600 hover:from-green-600 hover:to-blue-700"
        >
          <Upload className="w-4 h-4 mr-2" />
          Upload File
        </Button>

        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="my-files">My Files</TabsTrigger>
            <TabsTrigger value="shared">Shared</TabsTrigger>
          </TabsList>
        </Tabs>
      </div>

      <div className="flex-1 overflow-y-auto">
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsContent value="my-files" className="m-0 h-full">
            <FileGrid
              files={filteredFiles}
              loading={loading}
              searchQuery={searchQuery}
              onDownload={handleDownload}
              onDelete={handleDelete}
              showOwnerActions={true}
            />
          </TabsContent>

          <TabsContent value="shared" className="m-0 h-full">
            <FileGrid
              files={filteredFiles}
              loading={loading}
              searchQuery={searchQuery}
              onDownload={handleDownload}
              onDelete={handleDelete}
              showOwnerActions={false}
            />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}

interface FileGridProps {
  files: any[]
  loading: boolean
  searchQuery: string
  onDownload: (fileId: string, filename: string) => void
  onDelete: (fileId: string) => void
  showOwnerActions: boolean
}

function FileGrid({ files, loading, searchQuery, onDownload, onDelete, showOwnerActions }: FileGridProps) {
  if (loading) {
    return (
      <div className="p-4 grid grid-cols-1 gap-4">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="animate-pulse">
            <div className="bg-slate-200 dark:bg-slate-700 rounded-lg h-20" />
          </div>
        ))}
      </div>
    )
  }

  if (files.length === 0) {
    return (
      <div className="text-center py-8">
        <FileText className="w-12 h-12 text-slate-400 mx-auto mb-4" />
        <p className="text-slate-500 dark:text-slate-400">
          {searchQuery ? "No files found" : "No files yet"}
        </p>
      </div>
    )
  }

  return (
    <div className="p-4 space-y-3">
      {files.map((file, index) => (
        <motion.div
          key={file.id}
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: index * 0.05 }}
        >
          <FileCard
            file={file}
            onDownload={() => onDownload(file.file_id, file.filename)}
            onDelete={showOwnerActions ? () => onDelete(file.file_id) : undefined}
          />
        </motion.div>
      ))}
    </div>
  )
}
