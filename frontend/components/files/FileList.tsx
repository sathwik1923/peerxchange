"use client";

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
	Select,
	SelectContent,
	SelectItem,
	SelectTrigger,
	SelectValue,
} from "@/components/ui/select";
import { Search, Filter, Download, Share, Trash2, Upload } from "lucide-react";
import { FileCard } from "./FileCard";

// Mock types - replace with your actual types
interface FileItem {
	id: string;
	file_id: string;
	filename: string;
	file_type: string;
	file_size: number;
	upload_date: string;
	category: string;
	is_public?: boolean;
	shared_with?: string[];
	uploaded_by: string;
	download_count: number;
}

interface FileListProps {
	files?: {
		myFiles: FileItem[];
		sharedFiles: FileItem[];
	};
	onDownload?: (file: FileItem) => void;
	onShare?: (fileId: string, peerIds: string[]) => void;
	onDelete?: (fileId: string) => void;
}

export function FileList({
	files = { myFiles: [], sharedFiles: [] },
	onDownload = () => {},
	onShare = () => {},
	onDelete = () => {},
}: FileListProps) {
	const [loading, setLoading] = useState(false);
	const [searchQuery, setSearchQuery] = useState("");
	const [categoryFilter, setCategoryFilter] = useState("all");
	const [filteredFiles, setFilteredFiles] = useState<FileItem[]>([]);
	const [selectedFiles, setSelectedFiles] = useState<string[]>([]);

	useEffect(() => {
		loadFiles();
	}, []);

	useEffect(() => {
		filterFiles();
	}, [files.myFiles, files.sharedFiles, searchQuery, categoryFilter]);

	const loadFiles = async () => {
		setLoading(true);
		try {
			// In a real app, you would fetch files from API here
			console.log("Loading files...");
		} catch (error) {
			console.error("Failed to load files:", error);
		} finally {
			setLoading(false);
		}
	};

	const filterFiles = () => {
		const allFiles = [...files.myFiles, ...files.sharedFiles];
		let filtered = allFiles;

		if (searchQuery) {
			filtered = filtered.filter(
				(file) =>
					file.filename.toLowerCase().includes(searchQuery.toLowerCase()) ||
					file.category.toLowerCase().includes(searchQuery.toLowerCase())
			);
		}

		if (categoryFilter !== "all") {
			filtered = filtered.filter((file) => file.category === categoryFilter);
		}

		setFilteredFiles(filtered);
	};

	const handleFileSelect = (fileId: string) => {
		setSelectedFiles((prev) =>
			prev.includes(fileId)
				? prev.filter((id) => id !== fileId)
				: [...prev, fileId]
		);
	};

	const handleDownload = async (file: FileItem) => {
		try {
			onDownload(file);
		} catch (error) {
			console.error("Download failed:", error);
		}
	};

	const handleShare = async (fileId: string, peerIds: string[]) => {
		try {
			onShare(fileId, peerIds);
			loadFiles();
		} catch (error) {
			console.error("Share failed:", error);
		}
	};

	const handleDelete = async (fileId: string) => {
		try {
			onDelete(fileId);
			loadFiles();
		} catch (error) {
			console.error("Delete failed:", error);
		}
	};

	const formatFileSize = (bytes: number) => {
		if (bytes === 0) return "0 Bytes";
		const k = 1024;
		const sizes = ["Bytes", "KB", "MB", "GB"];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return (
			Number.parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + " " + sizes[i]
		);
	};
	const categories = Array.from(
		new Set(
			[...files.myFiles, ...files.sharedFiles].map((file) => file.category)
		)
	);

	const totalSize = filteredFiles.reduce(
		(sum, file) => sum + file.file_size,
		0
	);

	return (
		<div className="space-y-6">
			{/* Header with Stats */}
			<div className="flex items-center justify-between">
				<div className="space-y-1">
					<h3 className="text-lg font-semibold">File Management</h3>
					<p className="text-sm text-slate-600 dark:text-slate-400">
						{filteredFiles.length} files • {formatFileSize(totalSize)} total
					</p>
				</div>
				<div className="flex items-center space-x-2">
					<Badge variant="outline">{files.myFiles.length} My Files</Badge>
					<Badge variant="outline">{files.sharedFiles.length} Shared</Badge>
				</div>
			</div>

			{/* Filters */}
			<div className="flex items-center space-x-4">
				<div className="relative flex-1 max-w-md">
					<Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
					<Input
						placeholder="Search files..."
						className="pl-10"
						value={searchQuery}
						onChange={(e) => setSearchQuery(e.target.value)}
					/>
				</div>

				<Select value={categoryFilter} onValueChange={setCategoryFilter}>
					<SelectTrigger className="w-48">
						<SelectValue placeholder="Filter by category" />
					</SelectTrigger>
					<SelectContent>
						<SelectItem value="all">All Categories</SelectItem>
						{categories.map((category) => (
							<SelectItem key={category} value={category}>
								{category.charAt(0).toUpperCase() + category.slice(1)}
							</SelectItem>
						))}
					</SelectContent>
				</Select>

				<Button variant="outline" size="sm">
					<Filter className="w-4 h-4 mr-2" />
					Filter
				</Button>
			</div>

			{/* File Tabs */}
			<Tabs defaultValue="all" className="space-y-4">
				<TabsList>
					<TabsTrigger value="all">
						All Files ({filteredFiles.length})
					</TabsTrigger>
					<TabsTrigger value="my">
						My Files ({files.myFiles.length})
					</TabsTrigger>
					<TabsTrigger value="shared">
						Shared with Me ({files.sharedFiles.length})
					</TabsTrigger>
				</TabsList>

				<TabsContent value="all" className="space-y-4">
					{loading ? (
						<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
							{[...Array(6)].map((_, i) => (
								<div key={i} className="animate-pulse">
									<div className="bg-slate-200 dark:bg-slate-700 h-32 rounded-lg"></div>
								</div>
							))}
						</div>
					) : filteredFiles.length === 0 ? (
						<div className="text-center py-12">
							<Upload className="w-16 h-16 text-slate-400 mx-auto mb-4" />
							<h3 className="text-lg font-semibold text-slate-900 dark:text-white mb-2">
								No Files Found
							</h3>
							<p className="text-slate-600 dark:text-slate-400">
								{searchQuery || categoryFilter !== "all"
									? "Try adjusting your search or filters"
									: "Upload your first file to get started"}
							</p>
						</div>
					) : (
						<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
							{filteredFiles.map((file, index) => (
								<motion.div
									key={file.id}
									initial={{ opacity: 0, y: 20 }}
									animate={{ opacity: 1, y: 0 }}
									transition={{ delay: index * 0.05 }}>
									<FileCard
										file={file}
										isSelected={selectedFiles.includes(file.id)}
										onSelect={() => handleFileSelect(file.id)}
										onDownload={() => handleDownload(file)}
										onShare={(peerIds) => handleShare(file.file_id, peerIds)}
										onDelete={() => handleDelete(file.file_id)}
									/>
								</motion.div>
							))}
						</div>
					)}
				</TabsContent>

				<TabsContent value="my" className="space-y-4">
					<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
						{files.myFiles.map((file, index) => (
							<motion.div
								key={file.id}
								initial={{ opacity: 0, y: 20 }}
								animate={{ opacity: 1, y: 0 }}
								transition={{ delay: index * 0.05 }}>
								<FileCard
									file={file}
									isSelected={selectedFiles.includes(file.id)}
									onSelect={() => handleFileSelect(file.id)}
									onDownload={() => handleDownload(file)}
									onShare={(peerIds) => handleShare(file.file_id, peerIds)}
									onDelete={() => handleDelete(file.file_id)}
								/>
							</motion.div>
						))}
					</div>
				</TabsContent>

				<TabsContent value="shared" className="space-y-4">
					<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
						{files.sharedFiles.map((file, index) => (
							<motion.div
								key={file.id}
								initial={{ opacity: 0, y: 20 }}
								animate={{ opacity: 1, y: 0 }}
								transition={{ delay: index * 0.05 }}>
								<FileCard
									file={file}
									isSelected={selectedFiles.includes(file.id)}
									onSelect={() => handleFileSelect(file.id)}
									onDownload={() => handleDownload(file)}
									onShare={(peerIds) => handleShare(file.file_id, peerIds)}
									onDelete={() => handleDelete(file.file_id)}
								/>
							</motion.div>
						))}
					</div>
				</TabsContent>
			</Tabs>

			{/* Bulk Actions */}
			{selectedFiles.length > 0 && (
				<motion.div
					initial={{ opacity: 0, y: 20 }}
					animate={{ opacity: 1, y: 0 }}
					className="fixed bottom-6 left-1/2 transform -translate-x-1/2 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg shadow-lg p-4">
					<div className="flex items-center space-x-4">
						<span className="text-sm font-medium">
							{selectedFiles.length} file{selectedFiles.length > 1 ? "s" : ""}{" "}
							selected
						</span>
						<div className="flex items-center space-x-2">
							<Button size="sm" variant="outline">
								<Download className="w-4 h-4 mr-2" />
								Download
							</Button>
							<Button size="sm" variant="outline">
								<Share className="w-4 h-4 mr-2" />
								Share
							</Button>
							<Button size="sm" variant="destructive">
								<Trash2 className="w-4 h-4 mr-2" />
								Delete
							</Button>
						</div>
						<Button
							size="sm"
							variant="ghost"
							onClick={() => setSelectedFiles([])}>
							Cancel
						</Button>
					</div>
				</motion.div>
			)}
		</div>
	);
}
