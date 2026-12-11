"use client"

import { useRouter } from "next/navigation"
import { AuthLayout } from "@/components/auth/AuthLayout"
import { LoginForm } from "@/components/auth/LoginForm"

export default function LoginPage() {
  const router = useRouter()

  const handleLoginSuccess = () => {
    router.push("/dashboard")
  }

  return (
    <AuthLayout
      title="Welcome Back"
      subtitle="Sign in to your PeerXchange account"
    >
      <LoginForm onSuccess={handleLoginSuccess} />
    </AuthLayout>
  )
}
