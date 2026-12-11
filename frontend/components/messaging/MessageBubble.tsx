"use client"

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Button } from "@/components/ui/button"
import { CheckCircle2, Download, Paperclip } from "lucide-react"

interface MessageBubbleProps {
  message: any
  isOwn: boolean
  showAvatar: boolean
}

export function MessageBubble({ message, isOwn, showAvatar }: MessageBubbleProps) {
  const getMessageStatusIcon = (isRead: boolean) => {
    return isRead ? (
      <CheckCircle2 className="w-4 h-4 text-blue-500" />
    ) : (
      <CheckCircle2 className="w-4 h-4 text-gray-400" />
    )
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
        {showAvatar && !isOwn && (
          <Avatar className="w-8 h-8">
            <AvatarImage src="/placeholder.svg" />
            <AvatarFallback className="bg-gradient-to-r from-blue-500 to-purple-600 text-white text-xs">
              {message.sender_username?.substring(0, 2).toUpperCase() || "U"}
            </AvatarFallback>
          </Avatar>
        )}

        <div
          className={`px-4 py-2 rounded-2xl ${
            isOwn
              ? "bg-gradient-to-r from-blue-500 to-purple-600 text-white"
              : "bg-white dark:bg-slate-800 text-slate-900 dark:text-white border border-slate-200 dark:border-slate-700"
          }`}
        >
          {message.message_type === "file" ? (
            <div className="flex items-center space-x-2">
              <Paperclip className="w-4 h-4" />
              <span className="text-sm">{message.content}</span>
              <Button variant="ghost" size="sm" className="p-1 h-auto">
                <Download className="w-4 h-4" />
              </Button>
            </div>
          ) : (
            <p className="text-sm whitespace-pre-wrap">{message.content}</p>
          )}

          <div
            className={`flex items-center justify-between mt-1 space-x-2 ${isOwn ? "text-blue-100" : "text-slate-500"}`}
          >
            <span className="text-xs">{formatTime(message.timestamp)}</span>
            {isOwn && <div className="flex items-center">{getMessageStatusIcon(message.is_read)}</div>}
          </div>
        </div>

        {showAvatar && isOwn && (
          <div className="w-8 h-8" /> // Spacer for alignment
        )}
      </div>
    </div>
  )
}
