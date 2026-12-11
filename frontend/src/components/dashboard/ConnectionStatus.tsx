"use client"
import { motion } from "framer-motion"
import { Badge } from "@/components/ui/badge"
import { Wifi, WifiOff, Activity } from "lucide-react"
import { useApp } from "../../context/AppContext"
import { websocketService } from "../../services/websocket"

export function ConnectionStatus() {
  const { state } = useApp()
  const isConnected = websocketService.isConnected

  return (
    <motion.div
      initial={{ y: -50 }}
      animate={{ y: 0 }}
      className="fixed top-0 left-0 right-0 z-30 bg-white dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 px-4 py-2"
    >
      <div className="flex items-center justify-between max-w-7xl mx-auto">
        <div className="flex items-center space-x-4">
          {/* WebSocket Connection Status */}
          <div className="flex items-center space-x-2">
            <motion.div animate={{ scale: isConnected ? 1 : 0.8 }} className="relative">
              {isConnected ? <Wifi className="w-4 h-4 text-green-500" /> : <WifiOff className="w-4 h-4 text-red-500" />}
              <motion.div
                animate={{ scale: [1, 1.2, 1] }}
                transition={{ duration: 2, repeat: Number.POSITIVE_INFINITY }}
                className={`absolute -top-1 -right-1 w-2 h-2 rounded-full ${
                  isConnected ? "bg-green-500" : "bg-red-500"
                }`}
              />
            </motion.div>
            <span className="text-sm text-slate-600 dark:text-slate-400">
              {isConnected ? "Connected" : "Disconnected"}
            </span>
          </div>

          {/* Network Health */}
          <div className="flex items-center space-x-2">
            <Activity className="w-4 h-4 text-blue-500" />
            <Badge
              variant={
                state.blockchain.networkStats.network_health === "excellent"
                  ? "default"
                  : state.blockchain.networkStats.network_health === "good"
                    ? "secondary"
                    : "destructive"
              }
              className="text-xs"
            >
              {state.blockchain.networkStats.network_health}
            </Badge>
          </div>
        </div>

        <div className="flex items-center space-x-4 text-sm text-slate-600 dark:text-slate-400">
          <span>{state.blockchain.networkStats.online_users} users online</span>
          <span>•</span>
          <span>{state.connections.peers.length} peers connected</span>
        </div>
      </div>
    </motion.div>
  )
}
