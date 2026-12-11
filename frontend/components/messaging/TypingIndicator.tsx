"use client"

import { motion } from "framer-motion"

export function TypingIndicator() {
  return (
    <div className="px-4 pb-4">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex justify-start">
        <div className="bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-2xl px-4 py-2">
          <div className="flex space-x-1">
            <motion.div
              animate={{ scale: [1, 1.2, 1] }}
              transition={{ duration: 1, repeat: Number.POSITIVE_INFINITY, delay: 0 }}
              className="w-2 h-2 bg-slate-400 rounded-full"
            />
            <motion.div
              animate={{ scale: [1, 1.2, 1] }}
              transition={{ duration: 1, repeat: Number.POSITIVE_INFINITY, delay: 0.2 }}
              className="w-2 h-2 bg-slate-400 rounded-full"
            />
            <motion.div
              animate={{ scale: [1, 1.2, 1] }}
              transition={{ duration: 1, repeat: Number.POSITIVE_INFINITY, delay: 0.4 }}
              className="w-2 h-2 bg-slate-400 rounded-full"
            />
          </div>
        </div>
      </motion.div>
    </div>
  )
}
