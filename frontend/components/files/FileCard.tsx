"use client";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
	Download,
	Share,
	Trash2,
	FileText,
	ImageIcon,
	Video,
	Music,
	Archive,
	File,
} from "lucide-react";

interface FileCardProps {
	file: {
		id: string;
		filename: string;
		file_type: string;
		file_size: number;
		upload_date: string;
		is_public?: boolean;
		shared_with?: string[];
		uploaded_by: string;
		download_count: number;
	};
	isSelected?: boolean;
	onSelect?: () => void;
	onDownload: () => void;
	onDelete?: () => void;
	onShare?: (peerIds: string[]) => void;
}

export function FileCard({
	file,
	isSelected,
	onSelect,
	onDownload,
	onDelete,
	onShare,
}: FileCardProps) {
	const getFileIcon = (fileType: string) => {
		const type = fileType.toLowerCase();
		if (type.includes("image")) return ImageIcon;
		if (type.includes("video")) return Video;
		if (type.includes("audio")) return Music;
		if (type.includes("zip") || type.includes("rar")) return Archive;
		if (type.includes("pdf") || type.includes("document")) return FileText;
		return File;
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

	const formatDate = (dateString: string) => {
		return new Date(dateString).toLocaleDateString([], {
			year: "numeric",
			month: "short",
			day: "numeric",
		});
	};

	const FileIcon = getFileIcon(file.file_type);

	const handleShare = () => {
		if (onShare) {
			// For now, pass empty array - in real app this would be selected peer IDs
			onShare([]);
		}
	};

	return (
		<div
			className={`bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg p-4 hover:shadow-md transition-shadow cursor-pointer ${
				isSelected ? "ring-2 ring-blue-500" : ""
			}`}
			onClick={onSelect}>
			<div className="flex items-center space-x-4">
				<div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center flex-shrink-0">
					<FileIcon className="w-6 h-6 text-white" />
				</div>

				<div className="flex-1 min-w-0">
					<h3 className="font-semibold text-slate-900 dark:text-white truncate">
						{file.filename}
					</h3>
					<div className="flex items-center space-x-4 mt-1">
						<span className="text-sm text-slate-600 dark:text-slate-400">
							{formatFileSize(file.file_size)}
						</span>
						<span className="text-sm text-slate-600 dark:text-slate-400">
							{formatDate(file.upload_date)}
						</span>
						{file.is_public && <Badge variant="secondary">Public</Badge>}
						{file.shared_with && file.shared_with.length > 0 && (
							<Badge variant="outline">
								Shared with {file.shared_with.length}
							</Badge>
						)}
					</div>
					<p className="text-xs text-slate-500 mt-1">
						Uploaded by {file.uploaded_by} • {file.download_count} downloads
					</p>
				</div>

				<div
					className="flex items-center space-x-2"
					onClick={(e) => e.stopPropagation()}>
					<Button
						variant="ghost"
						size="sm"
						onClick={onDownload}
						title="Download">
						<Download className="w-4 h-4" />
					</Button>
					{onShare && (
						<Button
							variant="ghost"
							size="sm"
							onClick={handleShare}
							title="Share">
							<Share className="w-4 h-4" />
						</Button>
					)}
					{onDelete && (
						<Button
							variant="ghost"
							size="sm"
							onClick={onDelete}
							className="text-red-600 hover:text-red-700"
							title="Delete">
							<Trash2 className="w-4 h-4" />
						</Button>
					)}
				</div>
			</div>
		</div>
	);
}
