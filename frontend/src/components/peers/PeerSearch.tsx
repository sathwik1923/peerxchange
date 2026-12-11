"use client"

import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Search, UserPlus, Loader2, Users } from 'lucide-react'
import { useApp } from "../../context/AppContext"
import { apiService } from "../../services/api"
import type { Peer } from "../../types"

interface PeerSearchProps {
  searchQuery: string
}

export function PeerSearch({ searchQuery }: PeerSearchProps) {
  const { state, actions } = useApp()
  const [searchResults, setSearchResults] = useState<Peer[]>([])
  const [loading, setLoading] = useState(false)
  const [localSearchQuery, setLocalSearchQuery] = useState("")
  const [sendingRequests, setSendingRequests] = useState<Set<string>>(new Set())

  useEffect(() => {
    if (searchQuery) {
      setLocalSearchQuery(searchQuery)
      handleSearch(searchQuery)
    }
  }, [searchQuery])

  const handleSearch = async (query: string) => {
    if (!query.trim()) {
      setSearchResults([])
      return
    }

    setLoading(true)
    try {
      const results = await apiService.searchUsers(query.trim())
      // Filter out current user and already connected peers
      const filteredResults = results.filter(
        (peer) =>
          peer.peer_id !== state.auth.user?.peer_id &&
          !state.connections.peers.some((connectedPeer) => connectedPeer.peer_id === peer.peer_id),
      )
      setSearchResults(filteredResults)
    } catch (error) {
      console.error("Search failed:", error)
      setSearchResults([])
    } finally {
      setLoading(false)
    }
  }

  const handleSendConnectionRequest = async (peer: Peer) => {
    setSendingRequests((prev) => new Set(prev).add(peer.peer_id))

    try {
      await apiService.sendConnectionRequest(peer.username, `Hi ${peer.username}, I'd like to connect with you!`)
      actions.addNotification({
        type: "success",
        title: "Connection Request Sent",
        message: `Connection request sent to ${peer.username}`,
        read: false,
      })

      // Remove from search results
      setSearchResults((prev) => prev.filter((p) => p.peer_id !== peer.peer_id))
    } catch (error: any) {
      actions.addNotification({
        type: "error",
        title: "Failed to Send Request",
        message: error.response?.data?.message || "Failed to send connection request",
        read: false,
      })
    } finally {
      setSendingRequests((prev) => {
        const newSet = new Set(prev)
        newSet.delete(peer.peer_id)
        return newSet
      })
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "online":
        return "bg-green-500"
      case "busy":
        return "bg-yellow-500"
      case "offline":
        return "bg-gray-400"
      default:
        return "bg-gray-400"
    }
  }

  return (
    <div className="space-y-4">
      <div className="p-4 border-b border-slate-200 dark:border-slate-700">
        <div className="relative">
          <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <Input
            placeholder="Search for peers..."
            className="pl-10"
            value={localSearchQuery}
            onChange={(e) => {
              setLocalSearchQuery(e.target.value)
              handleSearch(e.target.value)
            }}
          />
        </div>
      </div>

      <div className="px-4">
        {loading ? (
          <div className="space-y-3">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="animate-pulse">
                <div className="flex items-center space-x-3 p-3">
                  <div className="w-10 h-10 bg-slate-200 dark:bg-slate-700 rounded-full" />
                  <div className="flex-1">
                    <div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-3/4 mb-2" />
                    <div className="h-3 bg-slate-200 dark:bg-slate-700 rounded w-1/2" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : searchResults.length === 0 ? (
          <div className="text-center py-8">
            {localSearchQuery ? (
              <>
                <Users className="w-12 h-12 text-slate-400 mx-auto mb-4" />
                <p className="text-slate-500 dark:text-slate-400">No peers found</p>
                <p className="text-sm text-slate-400 mt-2">Try searching with a different username</p>
              </>
            ) : (
              <>
                <Search className="w-12 h-12 text-slate-400 mx-auto mb-4" />
                <p className="text-slate-500 dark:text-slate-400">Search for peers to connect</p>
                <p className="text-sm text-slate-400 mt-2">Enter a username to find other users</p>
              </>
            )}
          </div>
        ) : (
          <div className="space-y-2">
            {searchResults.map((peer, index) => (
              <motion.div
                key={peer.peer_id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                className="p-3 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="relative">
                      <Avatar className="w-10 h-10">
                        <AvatarImage src="/placeholder.svg" />
                        <AvatarFallback>{peer.username.charAt(0).toUpperCase()}</AvatarFallback>
                      </Avatar>
                      <div
                        className={`absolute -bottom-1 -right-1 w-3 h-3 rounded-full border-2 border-white dark:border-slate-800 ${getStatusColor(
                          peer.status,
                        )}`}
                      />
                    </div>
                    <div>
                      <h3 className="font-semibold text-slate-900 dark:text-white">{peer.username}</h3>
                      <p className="text-sm text-slate-600 dark:text-slate-400">
                        {peer.peer_id.slice(0, 16)}...
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center space-x-2">
                    <Badge variant={peer.status === "online" ? "default" : "secondary"}>{peer.status}</Badge>
                    <Button
                      size="sm"
                      onClick={() => handleSendConnectionRequest(peer)}
                      disabled={sendingRequests.has(peer.peer_id)}
                      className="bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700"
                    >
                      {sendingRequests.has(peer.peer_id) ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <UserPlus className="w-4 h-4" />
                      )}
                    </Button>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
