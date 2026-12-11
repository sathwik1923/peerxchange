"use client"

import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Wifi, WifiOff } from "lucide-react"
import { useApp } from "@/context/AppContext"

export function ConnectionStatus() {
  const { state } = useApp()
  const [isConnected, setIsConnected] = useState(true)

  useEffect(() => {
    // Simulate connection status based on WebSocket state
    const interval = setInterval(() => {
      setIsConnected(Math.random() > 0.1)
    }, 5000)

    return () => clearInterval(interval)
  }, [])

  return (
    <motion.div
      animate={{ scale: isConnected ? 1 : 0.8 }}
      className="relative"
      title={isConnected ? "Connected" : "Disconnected"}
    >
      {isConnected ? <Wifi className="w-5 h-5 text-green-500" /> : <WifiOff className="w-5 h-5 text-red-500" />}
      <motion.div
        animate={{ scale: [1, 1.2, 1] }}
        transition={{ duration: 2, repeat: Number.POSITIVE_INFINITY }}
        className={`absolute -top-1 -right-1 w-2 h-2 rounded-full ${isConnected ? "bg-green-500" : "bg-red-500"}`}
      />
    </motion.div>
  )
}
