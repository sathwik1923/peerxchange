"use client"

import { useEffect } from "react"
import { motion } from "framer-motion"
import { Sidebar } from "./Sidebar"
import { ChatWindow } from "../messaging/ChatWindow"
import { ConnectionStatus } from "./ConnectionStatus"
import { useApp } from "../../context/AppContext"
import { Notification } from "../ui/Notification"

export function Dashboard() {
  const { state, dispatch } = useApp()

  useEffect(() => {
    // Set up periodic data refresh
    const interval = setInterval(() => {
      // Refresh online users, network stats, etc.
    }, 30000) // Every 30 seconds

    return () => clearInterval(interval)
  }, [])

  return (
    <div className="h-screen bg-slate-50 dark:bg-slate-900 flex overflow-hidden">
      {/* Connection Status Bar */}
      <ConnectionStatus />

      {/* Sidebar */}
      <motion.div
        initial={{ x: -300 }}
        animate={{ x: state.ui.sidebarOpen ? 0 : -280 }}
        transition={{ type: "spring", stiffness: 300, damping: 30 }}
        className="relative z-20"
      >
        <Sidebar />
      </motion.div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {state.messaging.activeChat ? (
          <ChatWindow />
        ) : (
          <div className="flex-1 flex items-center justify-center">
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              className="text-center max-w-md mx-auto p-8"
            >
              <div className="w-24 h-24 bg-gradient-to-r from-blue-500 to-purple-600 rounded-full flex items-center justify-center mx-auto mb-6">
                <svg className="w-12 h-12 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
                  />
                </svg>
              </div>
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white mb-4">Welcome to PeerXchange</h2>
              <p className="text-slate-600 dark:text-slate-400 mb-6">
                Select a conversation to start messaging, or search for peers to connect with.
              </p>
            </motion.div>
          </div>
        )}
      </div>

      {/* Notifications */}
      <div className="fixed top-4 right-4 z-50 space-y-2">
        {state.ui.notifications.map((notification) => (
          <Notification
            key={notification.id}
            notification={notification}
            onClose={(id) => dispatch({ type: "REMOVE_NOTIFICATION", payload: id })}
          />
        ))}
      </div>
    </div>
  )
}
