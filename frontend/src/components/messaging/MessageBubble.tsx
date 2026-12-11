"use client"

import React from "react"
import { motion } from "framer-motion"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Button } from "@/components/ui/button"
import { Download, FileText, ImageIcon, Video, Music, Archive, CheckCircle2, Circle, Clock } from "lucide-react"
import type { Message } from "../../types"

interface MessageBubbleProps {
  message: Message
  isOwn: boolean
  showAvatar: boolean
}

export function MessageBubble({ message, isOwn, showAvatar }: MessageBubbleProps) {
  const getStatusIcon = (status: string) => {
    switch (status) {
      case "sent":
        return <Circle className="w-3 h-3 text-slate-400" />
      case "delivered":
        return <CheckCircle2 className="w-3 h-3 text-slate-400" />
      case "read":
        return <CheckCircle2 className="w-3 h-3 text-blue-500" />
      default:
        return <Clock className="w-3 h-3 text-slate-400" />
    }
  }

  const getFileIcon = (mimeType: string) => {
    if (mimeType.startsWith("image/")) return ImageIcon
    if (mimeType.startsWith("video/")) return Video
    if (mimeType.startsWith("audio/")) return Music
    if (mimeType.includes("zip") || mimeType.includes("rar")) return Archive
    return FileText
  }

  const formatTime = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    })
  }

  return (
    <div className={`flex ${isOwn ? "justify-end" : "justify-start"} mb-4`}>
      <div className={`flex ${isOwn ? "flex-row-reverse" : "flex-row"} items-end space-x-2 max-w-xs lg:max-w-md`}>
        {/* Avatar */}
        {showAvatar && !isOwn && (
          <Avatar className="w-8 h-8">
            <AvatarImage src="/placeholder.svg" />
            <AvatarFallback className="text-xs">{message.sender_username.charAt(0).toUpperCase()}</AvatarFallback>
          </Avatar>
        )}

        {/* Message Content */}
        <motion.div
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className={`relative px-4 py-2 rounded-2xl ${
            isOwn
              ? "bg-gradient-to-r from-blue-500 to-purple-600 text-white"
              : "bg-white dark:bg-slate-700 text-slate-900 dark:text-white border border-slate-200 dark:border-slate-600"
          }`}
        >
          {/* Sender name for group messages */}
          {!isOwn && message.group_id && (
            <p className="text-xs font-medium text-blue-600 dark:text-blue-400 mb-1">{message.sender_username}</p>
          )}

          {/* Message content */}
          {message.message_type === "text" ? (
            <p className="text-sm break-words">{message.content}</p>
          ) : (
            <div className="flex items-center space-x-3">
              <div className={`p-2 rounded-lg ${isOwn ? "bg-white/20" : "bg-slate-100 dark:bg-slate-600"}`}>
                {React.createElement(getFileIcon(message.content), {
                  className: `w-5 h-5 ${isOwn ? "text-white" : "text-slate-600 dark:text-slate-300"}`,
                })}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{message.content}</p>
                <p className={`text-xs ${isOwn ? "text-blue-100" : "text-slate-500"}`}>File attachment</p>
              </div>
              <Button variant="ghost" size="sm" className={`p-1 h-auto ${isOwn ? "text-white hover:bg-white/20" : ""}`}>
                <Download className="w-4 h-4" />
              </Button>
            </div>
          )}

          {/* Timestamp and status */}
          <div className={`flex items-center justify-between mt-1 ${isOwn ? "text-blue-100" : "text-slate-500"}`}>
            <span className="text-xs">{formatTime(message.timestamp)}</span>
            {isOwn && <div className="ml-2 flex items-center">{getStatusIcon(message.status)}</div>}
          </div>

          {/* Message tail */}
          <div
            className={`absolute bottom-0 ${
              isOwn ? "right-0 translate-x-1" : "left-0 -translate-x-1"
            } w-0 h-0 border-l-8 border-r-8 border-t-8 ${
              isOwn
                ? "border-l-transparent border-r-purple-600 border-t-purple-600"
                : "border-l-white dark:border-l-slate-700 border-r-transparent border-t-white dark:border-t-slate-700"
            }`}
          />
        </motion.div>
      </div>
    </div>
  )
}
