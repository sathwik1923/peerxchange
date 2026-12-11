"use client"

import type React from "react"
import { useState, useRef } from "react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Send, Paperclip, Smile, Mic, X } from "lucide-react"
import { websocketService } from "../../services/websocket"

interface MessageInputProps {
  onSendMessage: (content: string, type?: "text" | "file") => Promise<void>
  conversationId: string
}

export function MessageInput({ onSendMessage, conversationId }: MessageInputProps) {
  const [message, setMessage] = useState("")
  const [isTyping, setIsTyping] = useState(false)
  const [attachedFile, setAttachedFile] = useState<File | null>(null)
  const [isRecording, setIsRecording] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const typingTimeoutRef = useRef<NodeJS.Timeout>()

  const handleInputChange = (value: string) => {
    setMessage(value)

    // Handle typing indicators
    if (value && !isTyping) {
      setIsTyping(true)
      websocketService.startTyping(conversationId)
    }

    // Clear existing timeout
    if (typingTimeoutRef.current) {
      clearTimeout(typingTimeoutRef.current)
    }

    // Set new timeout to stop typing indicator
    typingTimeoutRef.current = setTimeout(() => {
      setIsTyping(false)
      websocketService.stopTyping(conversationId)
    }, 1000)
  }

  const handleSendMessage = async () => {
    if (!message.trim() && !attachedFile) return

    try {
      if (attachedFile) {
        // Handle file upload and send
        // This would integrate with the file upload API
        await onSendMessage(attachedFile.name, "file")
        setAttachedFile(null)
      } else {
        await onSendMessage(message.trim())
      }

      setMessage("")
      setIsTyping(false)
      websocketService.stopTyping(conversationId)
    } catch (error) {
      console.error("Failed to send message:", error)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      setAttachedFile(file)
    }
  }

  const removeAttachedFile = () => {
    setAttachedFile(null)
    if (fileInputRef.current) {
      fileInputRef.current.value = ""
    }
  }

  return (
    <motion.div
      initial={{ y: 50 }}
      animate={{ y: 0 }}
      className="bg-white dark:bg-slate-800 border-t border-slate-200 dark:border-slate-700 p-4"
    >
      {/* File attachment preview */}
      {attachedFile && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-3 p-3 bg-slate-50 dark:bg-slate-700 rounded-lg flex items-center justify-between"
        >
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-blue-100 dark:bg-blue-900 rounded-lg flex items-center justify-center">
              <Paperclip className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-900 dark:text-white">{attachedFile.name}</p>
              <p className="text-xs text-slate-500">{(attachedFile.size / 1024 / 1024).toFixed(2)} MB</p>
            </div>
          </div>
          <Button variant="ghost" size="sm" onClick={removeAttachedFile}>
            <X className="w-4 h-4" />
          </Button>
        </motion.div>
      )}

      <div className="flex items-center space-x-2">
        {/* File attachment button */}
        <input ref={fileInputRef} type="file" onChange={handleFileSelect} className="hidden" accept="*/*" />
        <Button variant="ghost" size="sm" onClick={() => fileInputRef.current?.click()}>
          <Paperclip className="w-5 h-5" />
        </Button>

        {/* Message input */}
        <div className="flex-1 relative">
          <Input
            placeholder="Type a message..."
            value={message}
            onChange={(e) => handleInputChange(e.target.value)}
            onKeyPress={handleKeyPress}
            className="pr-10"
            disabled={isRecording}
          />
          <Button variant="ghost" size="sm" className="absolute right-2 top-1/2 transform -translate-y-1/2">
            <Smile className="w-4 h-4" />
          </Button>
        </div>

        {/* Voice recording button */}
        <Button
          variant="ghost"
          size="sm"
          onMouseDown={() => setIsRecording(true)}
          onMouseUp={() => setIsRecording(false)}
          onMouseLeave={() => setIsRecording(false)}
          className={`${isRecording ? "bg-red-100 text-red-600" : ""}`}
        >
          <Mic className="w-5 h-5" />
        </Button>

        {/* Send button */}
        <motion.div whileTap={{ scale: 0.95 }}>
          <Button
            onClick={handleSendMessage}
            disabled={!message.trim() && !attachedFile}
            className="bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
          </Button>
        </motion.div>
      </div>
    </motion.div>
  )
}
