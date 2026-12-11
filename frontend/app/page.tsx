"use client";

import { useState, useEffect } from "react";
import { motion, useScroll, useTransform } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
	MessageCircle,
	Shield,
	Users,
	FileIcon as FileShare,
	Zap,
	Globe,
	Lock,
	ArrowRight,
	Play,
	CheckCircle,
	TrendingUp,
	Activity,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useApp } from "@/context/AppContext";
import JWTDebugPanel from "@/components/jwtDebugComponent";

const features = [
	{
		icon: MessageCircle,
		title: "Decentralized Messaging",
		description:
			"End-to-end encrypted peer-to-peer communication without central servers",
		color: "from-blue-500 to-cyan-500",
	},
	{
		icon: Shield,
		title: "Blockchain Security",
		description:
			"Immutable audit trails and cryptographic proofs for all interactions",
		color: "from-green-500 to-emerald-500",
	},
	{
		icon: Users,
		title: "Smart Groups",
		description:
			"Dynamic group formation with Merkle tree membership verification",
		color: "from-purple-500 to-pink-500",
	},
	{
		icon: FileShare,
		title: "IPFS File Sharing",
		description: "Distributed file storage and sharing with content addressing",
		color: "from-orange-500 to-red-500",
	},
	{
		icon: Zap,
		title: "Real-time Sync",
		description:
			"Instant message delivery and status updates across all devices",
		color: "from-yellow-500 to-orange-500",
	},
	{
		icon: Globe,
		title: "Global Network",
		description:
			"Connect with peers worldwide without geographical restrictions",
		color: "from-indigo-500 to-blue-500",
	},
];

const stats = [
	{ label: "Active Users", value: "50K+", icon: Users },
	{ label: "Messages Sent", value: "2M+", icon: MessageCircle },
	{ label: "Files Shared", value: "100K+", icon: FileShare },
	{ label: "Uptime", value: "99.9%", icon: TrendingUp },
];

export default function LandingPage() {
	const [mounted, setMounted] = useState(false);
	const { scrollYProgress } = useScroll();
	const y = useTransform(scrollYProgress, [0, 1], ["0%", "50%"]);
	const opacity = useTransform(scrollYProgress, [0, 0.5], [1, 0]);
	const { state } = useApp();
	const router = useRouter();

	// useEffect(() => {
	//   if (state.auth.isLoading) return

	//   if (state.auth.isAuthenticated) {
	//     router.push("/dashboard")
	//   } else {
	//     router.push("/auth/login")
	//   }
	// }, [state.auth.isAuthenticated, state.auth.isLoading, router])

	useEffect(() => {
		setMounted(true);
	}, []);

	if (!mounted) return null;

	return (
		<div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-slate-100 dark:from-slate-950 dark:via-slate-900 dark:to-slate-800">
			{/* Navigation */}
			<motion.nav
				initial={{ y: -100 }}
				animate={{ y: 0 }}
				className="fixed top-0 w-full z-50 bg-white/80 dark:bg-slate-900/80 backdrop-blur-lg border-b border-slate-200 dark:border-slate-700">
				<div className="container mx-auto px-4 py-4 flex items-center justify-between">
					<motion.div
						className="flex items-center space-x-2"
						whileHover={{ scale: 1.05 }}>
						<div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
							<MessageCircle className="w-5 h-5 text-white" />
						</div>
						<span className="text-xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
							PeerXchange
						</span>
					</motion.div>

					<div className="hidden md:flex items-center space-x-8">
						<a
							href="#features"
							className="text-slate-600 dark:text-slate-300 hover:text-blue-600 dark:hover:text-blue-400 transition-colors">
							Features
						</a>
						<a
							href="#how-it-works"
							className="text-slate-600 dark:text-slate-300 hover:text-blue-600 dark:hover:text-blue-400 transition-colors">
							How it Works
						</a>
						<a
							href="#stats"
							className="text-slate-600 dark:text-slate-300 hover:text-blue-600 dark:hover:text-blue-400 transition-colors">
							Stats
						</a>
					</div>

					<div className="flex items-center space-x-4">
						<Link href="/auth">
							<Button
								variant="ghost"
								className="text-slate-600 dark:text-slate-300">
								Sign In
							</Button>
						</Link>
						<Link href="/auth">
							<Button className="bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700">
								Get Started
								<ArrowRight className="w-4 h-4 ml-2" />
							</Button>
						</Link>
					</div>
				</div>
			</motion.nav>

			{/* Hero Section */}
			<section className="relative pt-32 pb-20 overflow-hidden">
				<motion.div
					style={{ y, opacity }}
					className="absolute inset-0 bg-gradient-to-r from-blue-500/10 to-purple-600/10 dark:from-blue-500/5 dark:to-purple-600/5"
				/>

				<div className="container mx-auto px-4 relative z-10">
					<motion.div
						initial={{ opacity: 0, y: 50 }}
						animate={{ opacity: 1, y: 0 }}
						transition={{ duration: 0.8 }}
						className="text-center max-w-4xl mx-auto">
						<motion.div
							initial={{ scale: 0 }}
							animate={{ scale: 1 }}
							transition={{ delay: 0.2, type: "spring", stiffness: 200 }}
							className="inline-flex items-center space-x-2 bg-gradient-to-r from-blue-500/10 to-purple-600/10 dark:from-blue-500/20 dark:to-purple-600/20 rounded-full px-6 py-2 mb-8">
							<Activity className="w-4 h-4 text-blue-600 dark:text-blue-400" />
							<span className="text-sm font-medium text-blue-600 dark:text-blue-400">
								Decentralized • Secure • Real-time
							</span>
						</motion.div>

						<h1 className="text-5xl md:text-7xl font-bold mb-6 bg-gradient-to-r from-slate-900 via-blue-600 to-purple-600 dark:from-white dark:via-blue-400 dark:to-purple-400 bg-clip-text text-transparent leading-tight">
							The Future of
							<br />
							<motion.span
								initial={{ opacity: 0, x: -50 }}
								animate={{ opacity: 1, x: 0 }}
								transition={{ delay: 0.5, duration: 0.8 }}
								className="bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
								Peer Communication
							</motion.span>
						</h1>

						<motion.p
							initial={{ opacity: 0, y: 30 }}
							animate={{ opacity: 1, y: 0 }}
							transition={{ delay: 0.7, duration: 0.8 }}
							className="text-xl md:text-2xl text-slate-600 dark:text-slate-300 mb-12 leading-relaxed">
							Experience truly decentralized messaging with blockchain security,
							IPFS file sharing, and real-time peer-to-peer connections.
						</motion.p>

						<motion.div
							initial={{ opacity: 0, y: 30 }}
							animate={{ opacity: 1, y: 0 }}
							transition={{ delay: 0.9, duration: 0.8 }}
							className="flex flex-col sm:flex-row items-center justify-center space-y-4 sm:space-y-0 sm:space-x-6">
							<Link href="/auth">
								<Button
									size="lg"
									className="bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 text-white px-8 py-4 text-lg font-semibold rounded-xl shadow-lg hover:shadow-xl transition-all duration-300">
									Start Messaging
									<ArrowRight className="w-5 h-5 ml-2" />
								</Button>
							</Link>

							<Button
								variant="outline"
								size="lg"
								className="border-2 border-slate-300 dark:border-slate-600 px-8 py-4 text-lg font-semibold rounded-xl hover:bg-slate-50 dark:hover:bg-slate-800 transition-all duration-300 bg-transparent">
								<Play className="w-5 h-5 mr-2" />
								Watch Demo
							</Button>
						</motion.div>
					</motion.div>
				</div>

				{/* Floating Elements */}
				<motion.div
					animate={{
						y: [0, -20, 0],
						rotate: [0, 5, 0],
					}}
					transition={{
						duration: 6,
						repeat: Number.POSITIVE_INFINITY,
						ease: "easeInOut",
					}}
					className="absolute top-1/4 left-10 w-20 h-20 bg-gradient-to-r from-blue-400 to-purple-500 rounded-full opacity-20 blur-xl"
				/>
				<motion.div
					animate={{
						y: [0, 30, 0],
						rotate: [0, -5, 0],
					}}
					transition={{
						duration: 8,
						repeat: Number.POSITIVE_INFINITY,
						ease: "easeInOut",
						delay: 2,
					}}
					className="absolute top-1/3 right-10 w-32 h-32 bg-gradient-to-r from-purple-400 to-pink-500 rounded-full opacity-20 blur-xl"
				/>
			</section>

			{/* Features Section */}
			<section id="features" className="py-20 bg-white/50 dark:bg-slate-900/50">
				<div className="container mx-auto px-4">
					<motion.div
						initial={{ opacity: 0, y: 50 }}
						whileInView={{ opacity: 1, y: 0 }}
						transition={{ duration: 0.8 }}
						viewport={{ once: true }}
						className="text-center mb-16">
						<Badge
							variant="outline"
							className="mb-4 px-4 py-2 text-sm font-medium">
							Core Features
						</Badge>
						<h2 className="text-4xl md:text-5xl font-bold mb-6 bg-gradient-to-r from-slate-900 to-slate-600 dark:from-white dark:to-slate-300 bg-clip-text text-transparent">
							Built for the Decentralized Web
						</h2>
						<p className="text-xl text-slate-600 dark:text-slate-400 max-w-3xl mx-auto">
							PeerXchange combines cutting-edge technologies to deliver a
							secure, private, and efficient communication platform.
						</p>
					</motion.div>

					<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
						{features.map((feature, index) => (
							<motion.div
								key={feature.title}
								initial={{ opacity: 0, y: 50 }}
								whileInView={{ opacity: 1, y: 0 }}
								transition={{ duration: 0.6, delay: index * 0.1 }}
								viewport={{ once: true }}
								whileHover={{ y: -10, scale: 1.02 }}
								className="group">
								<Card className="h-full bg-white/80 dark:bg-slate-800/80 backdrop-blur-sm border-slate-200 dark:border-slate-700 hover:shadow-xl transition-all duration-300">
									<CardContent className="p-8">
										<div
											className={`w-16 h-16 rounded-2xl bg-gradient-to-r ${feature.color} p-4 mb-6 group-hover:scale-110 transition-transform duration-300`}>
											<feature.icon className="w-8 h-8 text-white" />
										</div>
										<h3 className="text-xl font-bold mb-4 text-slate-900 dark:text-white">
											{feature.title}
										</h3>
										<p className="text-slate-600 dark:text-slate-400 leading-relaxed">
											{feature.description}
										</p>
									</CardContent>
								</Card>
							</motion.div>
						))}
					</div>
				</div>
			</section>

			{/* How It Works Section */}
			<section id="how-it-works" className="py-20">
				<div className="container mx-auto px-4">
					<motion.div
						initial={{ opacity: 0, y: 50 }}
						whileInView={{ opacity: 1, y: 0 }}
						transition={{ duration: 0.8 }}
						viewport={{ once: true }}
						className="text-center mb-16">
						<Badge
							variant="outline"
							className="mb-4 px-4 py-2 text-sm font-medium">
							How It Works
						</Badge>
						<h2 className="text-4xl md:text-5xl font-bold mb-6 bg-gradient-to-r from-slate-900 to-slate-600 dark:from-white dark:to-slate-300 bg-clip-text text-transparent">
							Simple Steps to Decentralized Communication
						</h2>
					</motion.div>

					<div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl mx-auto">
						{[
							{
								step: "01",
								title: "Create Account",
								description:
									"Register with your unique peer ID generated from your credentials",
								icon: Users,
							},
							{
								step: "02",
								title: "Connect Peers",
								description:
									"Send connection requests and form secure peer-to-peer relationships",
								icon: MessageCircle,
							},
							{
								step: "03",
								title: "Start Exchanging",
								description:
									"Send messages, share files, and create groups with blockchain security",
								icon: FileShare,
							},
						].map((item, index) => (
							<motion.div
								key={item.step}
								initial={{ opacity: 0, y: 50 }}
								whileInView={{ opacity: 1, y: 0 }}
								transition={{ duration: 0.6, delay: index * 0.2 }}
								viewport={{ once: true }}
								className="text-center">
								<div className="relative mb-8">
									<div className="w-20 h-20 mx-auto bg-gradient-to-r from-blue-500 to-purple-600 rounded-full flex items-center justify-center mb-4">
										<item.icon className="w-10 h-10 text-white" />
									</div>
									<div className="absolute -top-2 -right-2 w-8 h-8 bg-gradient-to-r from-orange-400 to-red-500 rounded-full flex items-center justify-center text-white text-sm font-bold">
										{item.step}
									</div>
								</div>
								<h3 className="text-xl font-bold mb-4 text-slate-900 dark:text-white">
									{item.title}
								</h3>
								<p className="text-slate-600 dark:text-slate-400">
									{item.description}
								</p>
							</motion.div>
						))}
					</div>
				</div>
			</section>

			{/* Stats Section */}
			<section
				id="stats"
				className="py-20 bg-gradient-to-r from-blue-500 to-purple-600">
				<div className="container mx-auto px-4">
					<motion.div
						initial={{ opacity: 0, y: 50 }}
						whileInView={{ opacity: 1, y: 0 }}
						transition={{ duration: 0.8 }}
						viewport={{ once: true }}
						className="text-center mb-16">
						<h2 className="text-4xl md:text-5xl font-bold mb-6 text-white">
							Trusted by Thousands
						</h2>
						<p className="text-xl text-blue-100 max-w-3xl mx-auto">
							Join a growing community of users who value privacy, security, and
							decentralization.
						</p>
					</motion.div>

					<div className="grid grid-cols-2 md:grid-cols-4 gap-8">
						{stats.map((stat, index) => (
							<motion.div
								key={stat.label}
								initial={{ opacity: 0, scale: 0.5 }}
								whileInView={{ opacity: 1, scale: 1 }}
								transition={{ duration: 0.6, delay: index * 0.1 }}
								viewport={{ once: true }}
								className="text-center">
								<div className="w-16 h-16 mx-auto bg-white/20 rounded-full flex items-center justify-center mb-4">
									<stat.icon className="w-8 h-8 text-white" />
								</div>
								<div className="text-3xl md:text-4xl font-bold text-white mb-2">
									{stat.value}
								</div>
								<div className="text-blue-100">{stat.label}</div>
							</motion.div>
						))}
					</div>
				</div>
			</section>

			{/* CTA Section */}
			<section className="py-20 bg-slate-50 dark:bg-slate-900">
				<div className="container mx-auto px-4 text-center">
					<motion.div
						initial={{ opacity: 0, y: 50 }}
						whileInView={{ opacity: 1, y: 0 }}
						transition={{ duration: 0.8 }}
						viewport={{ once: true }}
						className="max-w-4xl mx-auto">
						<h2 className="text-4xl md:text-5xl font-bold mb-6 bg-gradient-to-r from-slate-900 to-slate-600 dark:from-white dark:to-slate-300 bg-clip-text text-transparent">
							Ready to Experience True Decentralization?
						</h2>
						<p className="text-xl text-slate-600 dark:text-slate-400 mb-12">
							Join PeerXchange today and take control of your digital
							communications.
						</p>

						<div className="flex flex-col sm:flex-row items-center justify-center space-y-4 sm:space-y-0 sm:space-x-6">
							<Link href="/auth">
								<Button
									size="lg"
									className="bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 text-white px-8 py-4 text-lg font-semibold rounded-xl shadow-lg hover:shadow-xl transition-all duration-300">
									Get Started Now
									<ArrowRight className="w-5 h-5 ml-2" />
								</Button>
							</Link>
						</div>

						<div className="mt-12 flex items-center justify-center space-x-8 text-sm text-slate-500 dark:text-slate-400">
							<div className="flex items-center space-x-2">
								<CheckCircle className="w-4 h-4 text-green-500" />
								<span>Free to use</span>
							</div>
							<div className="flex items-center space-x-2">
								<Lock className="w-4 h-4 text-green-500" />
								<span>End-to-end encrypted</span>
							</div>
							<div className="flex items-center space-x-2">
								<Shield className="w-4 h-4 text-green-500" />
								<span>Blockchain secured</span>
							</div>
						</div>
					</motion.div>
				</div>
			</section>
			<JWTDebugPanel />
			{/* Footer */}
			<footer className="py-12 bg-slate-900 dark:bg-slate-950">
				<div className="container mx-auto px-4">
					<div className="flex flex-col md:flex-row items-center justify-between">
						<div className="flex items-center space-x-2 mb-4 md:mb-0">
							<div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
								<MessageCircle className="w-5 h-5 text-white" />
							</div>
							<span className="text-xl font-bold text-white">PeerXchange</span>
						</div>

						<div className="text-slate-400 text-sm">
							© 2024 PeerXchange. Built for the decentralized future.
						</div>
					</div>
				</div>
			</footer>
		</div>
	);
}
