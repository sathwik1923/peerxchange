"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { useApp } from "@/context/AppContext"
import { Dashboard } from "@/components/dashboard/Dashboard"

export default function DashboardPage() {
  const { state } = useApp()
  const router = useRouter()

  useEffect(() => {
    if (!state.auth.isLoading && !state.auth.isAuthenticated) {
      router.push("/auth/login")
    }
  }, [state.auth.isAuthenticated, state.auth.isLoading, router])

  if (state.auth.isLoading) {
    return (
      <div className="h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-900">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <p className="text-slate-600 dark:text-slate-400">Loading PeerXchange...</p>
        </div>
      </div>
    )
  }

  if (!state.auth.isAuthenticated) {
    return null
  }

  return <Dashboard />
}
