"use client"
import { motion, AnimatePresence } from "framer-motion"
import type { Message } from "../../types"
import { MessageBubble } from "./MessageBubble"

interface MessageListProps {
  messages: Message[]
  currentUserId: string
}

export function MessageList({ messages, currentUserId }: MessageListProps) {
  return (
    <div className="p-4 space-y-4">
      <AnimatePresence initial={false}>
        {messages.map((message, index) => (
          <motion.div
            key={message.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.3, delay: index * 0.05 }}
          >
            <MessageBubble
              message={message}
              isOwn={message.sender_id === currentUserId}
              showAvatar={index === 0 || messages[index - 1].sender_id !== message.sender_id}
            />
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  )
}
