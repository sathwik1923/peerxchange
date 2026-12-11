"use client"

import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Search, Filter, Download, Shield, Activity, Clock, User, FileText } from 'lucide-react'
import { useApp } from "../../context/AppContext"
import { apiService } from "../../services/api"
import type { BlockchainEvent } from "../../types"

export function AuditLog() {
  const { state, dispatch } = useApp()
  const [loading, setLoading] = useState(false)
  const [searchQuery, setSearchQuery] = useState("")
  const [actionFilter, setActionFilter] = useState<string>("all")
  const [filteredEvents, setFilteredEvents] = useState<BlockchainEvent[]>([])

  useEffect(() => {
    loadBlockchainEvents()
  }, [])

  useEffect(() => {
    filterEvents()
  }, [state.blockchain.recentEvents, searchQuery, actionFilter])

  const loadBlockchainEvents = async () => {
    setLoading(true)
    try {
      const events = await apiService.getBlockchainLogs()
      dispatch({ type: "SET_BLOCKCHAIN_EVENTS", payload: events })
    } catch (error) {
      console.error("Failed to load blockchain events:", error)
    } finally {
      setLoading(false)
    }
  }

  const filterEvents = () => {
    let filtered = state.blockchain.recentEvents

    if (searchQuery) {
      filtered = filtered.filter(
        (event) =>
          event.action.toLowerCase().includes(searchQuery.toLowerCase()) ||
          event.peer_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
          JSON.stringify(event.details).toLowerCase().includes(searchQuery.toLowerCase()),
      )
    }

    if (actionFilter !== "all") {
      filtered = filtered.filter((event) => event.action === actionFilter)
    }

    setFilteredEvents(filtered)
  }

  const getActionIcon = (action: string) => {
    switch (action.toLowerCase()) {
      case "user_registered":
      case "user_login":
        return User
      case "message_sent":
      case "group_created":
        return Activity
      case "file_uploaded":
      case "file_shared":
        return FileText
      default:
        return Shield
    }
  }

  const getActionColor = (action: string) => {
    switch (action.toLowerCase()) {
      case "user_registered":
      case "group_created":
        return "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300"
      case "message_sent":
      case "file_shared":
        return "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300"
      case "file_uploaded":
        return "bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-300"
      case "user_login":
        return "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300"
      default:
        return "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300"
    }
  }

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString()
  }

  const exportEvents = () => {
    const dataStr = JSON.stringify(filteredEvents, null, 2)
    const dataUri = "data:application/json;charset=utf-8," + encodeURIComponent(dataStr)
    const exportFileDefaultName = `blockchain-events-${new Date().toISOString().split("T")[0]}.json`

    const linkElement = document.createElement("a")
    linkElement.setAttribute("href", dataUri)
    linkElement.setAttribute("download", exportFileDefaultName)
    linkElement.click()
  }

  const uniqueActions = [...new Set(state.blockchain.recentEvents.map((event) => event.action))]

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-6 border-b border-slate-200 dark:border-slate-700">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Blockchain Audit Log</h1>
            <p className="text-slate-600 dark:text-slate-400">
              Immutable record of all system activities and transactions
            </p>
          </div>
          <Button onClick={exportEvents} variant="outline">
            <Download className="w-4 h-4 mr-2" />
            Export
          </Button>
        </div>

        {/* Filters */}
        <div className="flex items-center space-x-4">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <Input
              placeholder="Search events..."
              className="pl-10"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <Select value={actionFilter} onValueChange={setActionFilter}>
            <SelectTrigger className="w-48">
              <SelectValue placeholder="Filter by action" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Actions</SelectItem>
              {uniqueActions.map((action) => (
                <SelectItem key={action} value={action}>
                  {action.replace(/_/g, " ").replace(/\b\w/g, (l) => l.toUpperCase())}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Badge variant="outline" className="flex items-center space-x-1">
            <Filter className="w-3 h-3" />
            <span>{filteredEvents.length} events</span>
          </Badge>
        </div>
      </div>

      {/* Events List */}
      <div className="flex-1 overflow-y-auto p-6">
        {loading ? (
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <Card key={i} className="animate-pulse">
                <CardContent className="p-4">
                  <div className="flex items-center space-x-4">
                    <div className="w-10 h-10 bg-slate-200 dark:bg-slate-700 rounded-full" />
                    <div className="flex-1">
                      <div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-3/4 mb-2" />
                      <div className="h-3 bg-slate-200 dark:bg-slate-700 rounded w-1/2" />
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : filteredEvents.length === 0 ? (
          <div className="text-center py-12">
            <Shield className="w-16 h-16 text-slate-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">No Events Found</h3>
            <p className="text-slate-600 dark:text-slate-400">
              {searchQuery || actionFilter !== "all"
                ? "Try adjusting your filters"
                : "Blockchain events will appear here"}
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {filteredEvents.map((event, index) => {
              const ActionIcon = getActionIcon(event.action)
              return (
                <motion.div
                  key={event.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.05 }}
                >
                  <Card className="hover:shadow-md transition-shadow">
                    <CardContent className="p-4">
                      <div className="flex items-start space-x-4">
                        <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-purple-600 rounded-full flex items-center justify-center flex-shrink-0">
                          <ActionIcon className="w-5 h-5 text-white" />
                        </div>

                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between mb-2">
                            <Badge className={getActionColor(event.action)}>
                              {event.action.replace(/_/g, " ").replace(/\b\w/g, (l) => l.toUpperCase())}
                            </Badge>
                            <div className="flex items-center text-sm text-slate-500">
                              <Clock className="w-4 h-4 mr-1" />
                              {formatTimestamp(event.timestamp)}
                            </div>
                          </div>

                          <div className="space-y-2">
                            <div className="flex items-center space-x-2 text-sm">
                              <span className="font-medium text-slate-700 dark:text-slate-300">Peer ID:</span>
                              <code className="bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded text-xs">
                                {event.peer_id.slice(0, 16)}...
                              </code>
                            </div>

                            {Object.keys(event.details).length > 0 && (
                              <div className="text-sm">
                                <span className="font-medium text-slate-700 dark:text-slate-300">Details:</span>
                                <pre className="mt-1 bg-slate-50 dark:bg-slate-800 p-2 rounded text-xs overflow-x-auto">
                                  {JSON.stringify(event.details, null, 2)}
                                </pre>
                              </div>
                            )}

                            <div className="flex items-center space-x-4 text-xs text-slate-500">
                              <span>Block: {event.block_hash.slice(0, 16)}...</span>
                              <span>Previous: {event.prev_hash.slice(0, 16)}...</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </motion.div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
