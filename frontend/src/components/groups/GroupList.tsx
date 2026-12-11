"use client"

import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Plus, Users, Crown, Clock } from 'lucide-react'
import { useApp } from "../../context/AppContext"
import { apiService } from "../../services/api"
import { GroupCreation } from "./GroupCreation"

interface GroupListProps {
  searchQuery: string
}

export function GroupList({ searchQuery }: GroupListProps) {
  const { state, dispatch } = useApp()
  const [showCreateGroup, setShowCreateGroup] = useState(false)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadGroups()
  }, [])

  const loadGroups = async () => {
    setLoading(true)
    try {
      const groupsData = await apiService.getMyGroupMembers()
      dispatch({ type: "SET_GROUPS", payload: groupsData.groups || [] })
    } catch (error) {
      console.error("Failed to load groups:", error)
    } finally {
      setLoading(false)
    }
  }

  const filteredGroups = state.connections.groups.filter((group) =>
    group.name.toLowerCase().includes(searchQuery.toLowerCase()),
  )

  const handleSelectGroup = (groupId: string) => {
    dispatch({ type: "SET_ACTIVE_CHAT", payload: `group_${groupId}` })
  }

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp)
    const now = new Date()
    const diffInHours = (now.getTime() - date.getTime()) / (1000 * 60 * 60)

    if (diffInHours < 24) {
      return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    } else {
      return date.toLocaleDateString([], { month: "short", day: "numeric" })
    }
  }

  if (showCreateGroup) {
    return <GroupCreation onClose={() => setShowCreateGroup(false)} onSuccess={loadGroups} />
  }

  return (
    <div className="h-full flex flex-col">
      <div className="p-4 border-b border-slate-200 dark:border-slate-700">
        <Button
          onClick={() => setShowCreateGroup(true)}
          className="w-full bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700"
        >
          <Plus className="w-4 h-4 mr-2" />
          Create Group
        </Button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-2">
        {loading ? (
          <div className="space-y-3">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="animate-pulse">
                <div className="flex items-center space-x-3 p-3">
                  <div className="w-12 h-12 bg-slate-200 dark:bg-slate-700 rounded-full" />
                  <div className="flex-1">
                    <div className="h-4 bg-slate-200 dark:bg-slate-700 rounded w-3/4 mb-2" />
                    <div className="h-3 bg-slate-200 dark:bg-slate-700 rounded w-1/2" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : filteredGroups.length === 0 ? (
          <div className="text-center py-8">
            <Users className="w-12 h-12 text-slate-400 mx-auto mb-4" />
            <p className="text-slate-500 dark:text-slate-400">
              {searchQuery ? "No groups found" : "No groups yet"}
            </p>
            <p className="text-sm text-slate-400 mt-2">Create a group to start collaborating</p>
          </div>
        ) : (
          filteredGroups.map((group, index) => (
            <motion.div
              key={group.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
              onClick={() => handleSelectGroup(group.group_id)}
              className="p-3 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-700 cursor-pointer transition-all duration-200"
            >
              <div className="flex items-center space-x-3">
                <Avatar className="w-12 h-12">
                  <AvatarImage src={`/placeholder-icon.png?height=48&width=48&text=${group.name.charAt(0)}`} />
                  <AvatarFallback className="bg-gradient-to-r from-purple-500 to-pink-500 text-white">
                    {group.name.charAt(0).toUpperCase()}
                  </AvatarFallback>
                </Avatar>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center space-x-2">
                      <h3 className="font-semibold text-slate-900 dark:text-white truncate">{group.name}</h3>
                      {group.leader_id === state.auth.user?.peer_id && (
                        <Crown className="w-4 h-4 text-yellow-500" />
                      )}
                    </div>
                    <span className="text-xs text-slate-500">{formatTime(group.created_at)}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <p className="text-sm text-slate-600 dark:text-slate-400 truncate">{group.description}</p>
                    <Badge variant="secondary" className="ml-2">
                      {group.group_size}
                    </Badge>
                  </div>
                </div>
              </div>
            </motion.div>
          ))
        )}
      </div>
    </div>
  )
}
