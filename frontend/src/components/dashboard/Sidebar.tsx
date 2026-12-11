"use client"

import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Badge } from "@/components/ui/badge"
import { MessageCircle, Users, FileText, Search, Plus, Bell, LogOut, Globe, Activity, Menu, X } from "lucide-react"
import { useApp } from "../../context/AppContext"
import { ConversationList } from "../messaging/ConversationList"
import { GroupList } from "../groups/GroupList"
import { FileList } from "../files/FileList"
import { PeerSearch } from "../peers/PeerSearch"
import { ConnectionRequests } from "../peers/ConnectionRequests"

export function Sidebar() {
  const { state, dispatch, actions } = useApp()
  const [activeTab, setActiveTab] = useState("chats")
  const [searchQuery, setSearchQuery] = useState("")
  const [showMobileMenu, setShowMobileMenu] = useState(false)

  const handleLogout = () => {
    actions.logout()
  }

  const toggleSidebar = () => {
    dispatch({ type: "TOGGLE_SIDEBAR" })
  }

  const unreadCount = Object.values(state.messaging.unreadCounts).reduce((sum, count) => sum + count, 0)
  const pendingRequestsCount = state.connections.connectionRequests.filter((req) => req.status === "pending").length

  return (
    <>
      {/* Mobile Menu Button */}
      <Button
        variant="ghost"
        size="sm"
        onClick={() => setShowMobileMenu(!showMobileMenu)}
        className="md:hidden fixed top-4 left-4 z-50 bg-white dark:bg-slate-800 shadow-lg"
      >
        {showMobileMenu ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
      </Button>

      {/* Sidebar */}
      <motion.div
        initial={{ x: -300 }}
        animate={{ x: 0 }}
        className={`w-80 bg-white dark:bg-slate-800 border-r border-slate-200 dark:border-slate-700 flex flex-col h-full ${
          showMobileMenu ? "fixed inset-y-0 left-0 z-40 md:relative" : "hidden md:flex"
        }`}
      >
        {/* Header */}
        <div className="p-4 border-b border-slate-200 dark:border-slate-700">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-2">
              <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                <MessageCircle className="w-5 h-5 text-white" />
              </div>
              <span className="text-lg font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                PeerXchange
              </span>
            </div>
            <div className="flex items-center space-x-2">
              <Button variant="ghost" size="sm" className="relative">
                <Bell className="w-5 h-5" />
                {state.ui.notifications.length > 0 && (
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white text-xs rounded-full flex items-center justify-center"
                  >
                    {state.ui.notifications.length}
                  </motion.div>
                )}
              </Button>
              <Button variant="ghost" size="sm" onClick={handleLogout}>
                <LogOut className="w-5 h-5" />
              </Button>
            </div>
          </div>

          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <Input
              placeholder="Search conversations..."
              className="pl-10"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
        </div>

        {/* User Info */}
        <div className="p-4 border-b border-slate-200 dark:border-slate-700">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-gradient-to-r from-green-400 to-blue-500 rounded-full flex items-center justify-center">
              <span className="text-white font-semibold">{state.auth.user?.username.charAt(0).toUpperCase()}</span>
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-slate-900 dark:text-white truncate">{state.auth.user?.username}</h3>
              <p className="text-sm text-slate-600 dark:text-slate-400 truncate">
                {state.auth.user?.peer_id.slice(0, 16)}...
              </p>
            </div>
            <div className="flex items-center space-x-1">
              <div className="w-3 h-3 bg-green-500 rounded-full"></div>
              <span className="text-xs text-slate-500">Online</span>
            </div>
          </div>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="flex-1 flex flex-col">
          <TabsList className="grid w-full grid-cols-4 m-4">
            <TabsTrigger value="chats" className="text-xs relative">
              <MessageCircle className="w-4 h-4 mr-1" />
              Chats
              {unreadCount > 0 && (
                <Badge variant="destructive" className="absolute -top-2 -right-2 w-5 h-5 p-0 text-xs">
                  {unreadCount}
                </Badge>
              )}
            </TabsTrigger>
            <TabsTrigger value="groups" className="text-xs">
              <Users className="w-4 h-4 mr-1" />
              Groups
            </TabsTrigger>
            <TabsTrigger value="files" className="text-xs">
              <FileText className="w-4 h-4 mr-1" />
              Files
            </TabsTrigger>
            <TabsTrigger value="peers" className="text-xs relative">
              <Globe className="w-4 h-4 mr-1" />
              Peers
              {pendingRequestsCount > 0 && (
                <Badge variant="secondary" className="absolute -top-2 -right-2 w-5 h-5 p-0 text-xs">
                  {pendingRequestsCount}
                </Badge>
              )}
            </TabsTrigger>
          </TabsList>

          <div className="flex-1 overflow-hidden">
            <TabsContent value="chats" className="h-full m-0">
              <ConversationList searchQuery={searchQuery} />
            </TabsContent>

            <TabsContent value="groups" className="h-full m-0">
              <GroupList searchQuery={searchQuery} />
            </TabsContent>

            <TabsContent value="files" className="h-full m-0">
              <FileList searchQuery={searchQuery} />
            </TabsContent>

            <TabsContent value="peers" className="h-full m-0">
              <div className="h-full flex flex-col">
                <div className="p-4 border-b border-slate-200 dark:border-slate-700">
                  <Button className="w-full mb-4 bg-gradient-to-r from-purple-500 to-pink-600 hover:from-purple-600 hover:to-pink-700">
                    <Plus className="w-4 h-4 mr-2" />
                    Find Peers
                  </Button>
                </div>
                <div className="flex-1 overflow-y-auto">
                  <ConnectionRequests />
                  <PeerSearch searchQuery={searchQuery} />
                </div>
              </div>
            </TabsContent>
          </div>
        </Tabs>

        {/* Network Status */}
        <div className="p-4 border-t border-slate-200 dark:border-slate-700">
          <div className="flex items-center justify-between text-sm">
            <div className="flex items-center space-x-2">
              <Activity className="w-4 h-4 text-green-500" />
              <span className="text-slate-600 dark:text-slate-400">Network</span>
            </div>
            <Badge variant="secondary" className="bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300">
              {state.blockchain.networkStats.network_health}
            </Badge>
          </div>
          <div className="mt-2 text-xs text-slate-500 space-y-1">
            <div className="flex justify-between">
              <span>Online Users:</span>
              <span>{state.blockchain.networkStats.online_users}</span>
            </div>
            <div className="flex justify-between">
              <span>Connected Peers:</span>
              <span>{state.connections.peers.length}</span>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Mobile Overlay */}
      <AnimatePresence>
        {showMobileMenu && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setShowMobileMenu(false)}
            className="md:hidden fixed inset-0 bg-black/50 z-30"
          />
        )}
      </AnimatePresence>
    </>
  )
}
