"use client"

import { useState } from "react"
import { motion } from "framer-motion"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Checkbox } from "@/components/ui/checkbox"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Users, X, Plus } from "lucide-react"
import { useApp } from "@/context/AppContext"

interface GroupCreationProps {
  onClose: () => void
}

export function GroupCreation({ onClose }: GroupCreationProps) {
  const { state, actions } = useApp()
  const [groupName, setGroupName] = useState("")
  const [description, setDescription] = useState("")
  const [selectedMembers, setSelectedMembers] = useState<string[]>([])
  const [creating, setCreating] = useState(false)

  const handleCreateGroup = async () => {
    if (!groupName.trim()) return

    setCreating(true)
    try {
      // This would call the API to create a group
      console.log("Creating group:", { groupName, description, selectedMembers })

      actions.addNotification({
        type: "success",
        title: "Group Created",
        message: `Group "${groupName}" has been created successfully!`,
        read: false,
      })

      onClose()
    } catch (error) {
      console.error("Failed to create group:", error)
      actions.addNotification({
        type: "error",
        title: "Group Creation Failed",
        message: "Failed to create group. Please try again.",
        read: false,
      })
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="h-full flex items-center justify-center p-4">
      <motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} className="w-full max-w-md">
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center">
                <Users className="w-5 h-5 mr-2" />
                Create Group
              </CardTitle>
              <Button variant="ghost" size="sm" onClick={onClose}>
                <X className="w-4 h-4" />
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="groupName">Group Name</Label>
              <Input
                id="groupName"
                placeholder="Enter group name"
                value={groupName}
                onChange={(e) => setGroupName(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="description">Description</Label>
              <Textarea
                id="description"
                placeholder="Enter group description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={3}
              />
            </div>

            <div className="space-y-2">
              <Label>Add Members</Label>
              <div className="max-h-48 overflow-y-auto space-y-2 border rounded-lg p-2">
                {state.connections.peers.length === 0 ? (
                  <p className="text-sm text-slate-500 text-center py-4">No peers available to add</p>
                ) : (
                  state.connections.peers.map((peer) => (
                    <div
                      key={peer.peer_id}
                      className="flex items-center space-x-3 p-2 rounded hover:bg-slate-50 dark:hover:bg-slate-700"
                    >
                      <Checkbox
                        id={peer.peer_id}
                        checked={selectedMembers.includes(peer.peer_id)}
                        onCheckedChange={(checked) => {
                          if (checked) {
                            setSelectedMembers([...selectedMembers, peer.peer_id])
                          } else {
                            setSelectedMembers(selectedMembers.filter((id) => id !== peer.peer_id))
                          }
                        }}
                      />
                      <Avatar className="w-8 h-8">
                        <AvatarFallback className="bg-gradient-to-r from-blue-500 to-purple-600 text-white text-xs">
                          {peer.username.substring(0, 2).toUpperCase()}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-slate-900 dark:text-white truncate">{peer.username}</p>
                        <p className="text-xs text-slate-500 capitalize">{peer.status}</p>
                      </div>
                    </div>
                  ))
                )}
              </div>
              {selectedMembers.length > 0 && (
                <p className="text-sm text-slate-600 dark:text-slate-400">
                  {selectedMembers.length} member{selectedMembers.length !== 1 ? "s" : ""} selected
                </p>
              )}
            </div>

            <div className="flex space-x-2">
              <Button
                onClick={handleCreateGroup}
                disabled={!groupName.trim() || creating}
                className="flex-1 bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700"
              >
                {creating ? (
                  "Creating..."
                ) : (
                  <>
                    <Plus className="w-4 h-4 mr-2" />
                    Create Group
                  </>
                )}
              </Button>
              <Button variant="outline" onClick={onClose} disabled={creating}>
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      </motion.div>
    </div>
  )
}
