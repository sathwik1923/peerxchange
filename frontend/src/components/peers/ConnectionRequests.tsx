"use client"

import { useState, useEffect } from "react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Check, X, Clock, UserCheck, UserX } from 'lucide-react'
import { useApp } from "../../context/AppContext"
import { apiService } from "../../services/api"

export function ConnectionRequests() {
  const { state, dispatch, actions } = useApp()
  const [loading, setLoading] = useState(false)
  const [processingRequests, setProcessingRequests] = useState<Set<string>>(new Set())

  useEffect(() => {
    loadConnectionRequests()
  }, [])

  const loadConnectionRequests = async () => {
    setLoading(true)
    try {
      const requests = await apiService.getPendingRequests()
      dispatch({ type: "SET_CONNECTION_REQUESTS", payload: requests.pending_requests || [] })
    } catch (error) {
      console.error("Failed to load connection requests:", error)
    } finally {
      setLoading(false)
    }
  }

  const handleRequestResponse = async (requestId: string, action: "accept" | "reject") => {
    setProcessingRequests((prev) => new Set(prev).add(requestId))

    try {
      await apiService.respondToConnectionRequest(requestId, action)
      
      actions.addNotification({
        type: "success",
        title: `Connection ${action === "accept" ? "Accepted" : "Rejected"}`,
        message: `Connection request has been ${action}ed`,
        read: false,
      })

      // Reload requests and connections
      await loadConnectionRequests()
      
      // If accepted, reload peer list
      if (action === "accept") {
        // This would typically reload the peer connections
        // For now, we'll just show a success message
      }
    } catch (error: any) {
      actions.addNotification({
        type: "error",
        title: "Action Failed",
        message: error.response?.data?.message || `Failed to ${action} connection request`,
        read: false,
      })
    } finally {
      setProcessingRequests((prev) => {
        const newSet = new Set(prev)
        newSet.delete(requestId)
        return newSet
      })
    }
  }

  const pendingRequests = state.connections.connectionRequests.filter((req) => req.status === "pending")

  if (loading) {
    return (
      <div className="p-4">
        <h3 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Connection Requests</h3>
        <div className="space-y-3">
          {[...Array(2)].map((_, i) => (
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
      </div>
    )
  }

  if (pendingRequests.length === 0) {
    return (
      <div className="p-4">
        <h3 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Connection Requests</h3>
        <div className="text-center py-6">
          <UserCheck className="w-8 h-8 text-slate-400 mx-auto mb-2" />
          <p className="text-sm text-slate-500 dark:text-slate-400">No pending requests</p>
        </div>
      </div>
    )
  }

  return (
    <div className="p-4 border-b border-slate-200 dark:border-slate-700">
      <h3 className="text-sm font-semibold text-slate-900 dark:text-white mb-3 flex items-center">
        Connection Requests
        <Badge variant="secondary" className="ml-2">
          {pendingRequests.length}
        </Badge>
      </h3>

      <div className="space-y-3">
        {pendingRequests.map((request, index) => (
          <motion.div
            key={request.id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.05 }}
            className="p-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800"
          >
            <div className="flex items-start space-x-3">
              <Avatar className="w-10 h-10">
                <AvatarImage src="/placeholder.svg" />
                <AvatarFallback>{request.sender_username.charAt(0).toUpperCase()}</AvatarFallback>
              </Avatar>

              <div className="flex-1 min-w-0">
                <div className="flex items-center space-x-2 mb-1">
                  <h4 className="font-semibold text-slate-900 dark:text-white">{request.sender_username}</h4>
                  <Badge variant="outline" className="text-xs">
                    <Clock className="w-3 h-3 mr-1" />
                    {new Date(request.created_at).toLocaleDateString()}
                  </Badge>
                </div>
                <p className="text-sm text-slate-600 dark:text-slate-400 mb-3">{request.message}</p>

                <div className="flex items-center space-x-2">
                  <Button
                    size="sm"
                    onClick={() => handleRequestResponse(request.id, "accept")}
                    disabled={processingRequests.has(request.id)}
                    className="bg-green-600 hover:bg-green-700 text-white"
                  >
                    {processingRequests.has(request.id) ? (
                      <Clock className="w-4 h-4 animate-spin" />
                    ) : (
                      <Check className="w-4 h-4" />
                    )}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleRequestResponse(request.id, "reject")}
                    disabled={processingRequests.has(request.id)}
                    className="border-red-200 text-red-600 hover:bg-red-50"
                  >
                    {processingRequests.has(request.id) ? (
                      <Clock className="w-4 h-4 animate-spin" />
                    ) : (
                      <X className="w-4 h-4" />
                    )}
                  </Button>
                </div>
              </div>
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  )
}
