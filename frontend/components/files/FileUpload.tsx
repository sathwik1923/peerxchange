"use client";

import React, { useState, useRef } from "react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Checkbox } from "@/components/ui/checkbox";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Upload, X, File, Check } from "lucide-react";

interface FileUploadProps {
	onClose: () => void;
	onUpload: (
		file: File,
		isPublic: boolean,
		sharedWith: string[]
	) => Promise<void>;
	peers?: Array<{
		peer_id: string;
		username: string;
	}>;
}

export function FileUpload({ onClose, onUpload, peers = [] }: FileUploadProps) {
	const [selectedFile, setSelectedFile] = useState<File | null>(null);
	const [isPublic, setIsPublic] = useState(false);
	const [sharedWith, setSharedWith] = useState<string[]>([]);
	const [uploading, setUploading] = useState(false);
	const [uploadProgress, setUploadProgress] = useState(0);
	const [dragOver, setDragOver] = useState(false);
	const fileInputRef = useRef<HTMLInputElement>(null);

	const handleFileSelect = (file: File) => {
		setSelectedFile(file);
	};

	const handleDrop = (e: React.DragEvent) => {
		e.preventDefault();
		setDragOver(false);
		const files = Array.from(e.dataTransfer.files);
		if (files.length > 0) {
			handleFileSelect(files[0]);
		}
	};

	const handleDragOver = (e: React.DragEvent) => {
		e.preventDefault();
		setDragOver(true);
	};

	const handleDragLeave = (e: React.DragEvent) => {
		e.preventDefault();
		setDragOver(false);
	};

	const handleUpload = async () => {
		if (!selectedFile) return;

		setUploading(true);
		setUploadProgress(0);

		try {
			// Simulate upload progress
			const interval = setInterval(() => {
				setUploadProgress((prev) => {
					if (prev >= 90) {
						clearInterval(interval);
						return prev;
					}
					return prev + 10;
				});
			}, 200);

			await onUpload(selectedFile, isPublic, sharedWith);
			setUploadProgress(100);

			setTimeout(() => {
				onClose();
			}, 1000);
		} catch (error) {
			console.error("Upload failed:", error);
		} finally {
			setUploading(false);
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

	const handlePeerSelection = (peerId: string, checked: boolean) => {
		if (checked) {
			setSharedWith([...sharedWith, peerId]);
		} else {
			setSharedWith(sharedWith.filter((id) => id !== peerId));
		}
	};

	return (
		<div className="h-full flex items-center justify-center p-4">
			<motion.div
				initial={{ opacity: 0, scale: 0.9 }}
				animate={{ opacity: 1, scale: 1 }}
				className="w-full max-w-md">
				<Card>
					<CardHeader>
						<div className="flex items-center justify-between">
							<CardTitle className="flex items-center">
								<Upload className="w-5 h-5 mr-2" />
								Upload File
							</CardTitle>
							<Button variant="ghost" size="sm" onClick={onClose}>
								<X className="w-4 h-4" />
							</Button>
						</div>
					</CardHeader>
					<CardContent className="space-y-4">
						{!selectedFile ? (
							<div
								className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors cursor-pointer ${
									dragOver
										? "border-blue-500 bg-blue-50 dark:bg-blue-900/20"
										: "border-slate-300 dark:border-slate-600"
								}`}
								onDrop={handleDrop}
								onDragOver={handleDragOver}
								onDragLeave={handleDragLeave}
								onClick={() => fileInputRef.current?.click()}>
								<Upload className="w-12 h-12 text-slate-400 mx-auto mb-4" />
								<p className="text-slate-600 dark:text-slate-400 mb-2">
									Drop your file here or click to browse
								</p>
								<p className="text-sm text-slate-500">
									Maximum file size: 100MB
								</p>
								<input
									ref={fileInputRef}
									type="file"
									className="hidden"
									onChange={(e) => {
										const file = e.target.files?.[0];
										if (file) handleFileSelect(file);
									}}
								/>
							</div>
						) : (
							<div className="space-y-4">
								<div className="flex items-center space-x-3 p-3 bg-slate-50 dark:bg-slate-700 rounded-lg">
									<File className="w-8 h-8 text-blue-500" />
									<div className="flex-1 min-w-0">
										<p className="font-medium text-slate-900 dark:text-white truncate">
											{selectedFile.name}
										</p>
										<p className="text-sm text-slate-500">
											{formatFileSize(selectedFile.size)}
										</p>
									</div>
									<Button
										variant="ghost"
										size="sm"
										onClick={() => setSelectedFile(null)}>
										<X className="w-4 h-4" />
									</Button>
								</div>

								{uploading && (
									<div className="space-y-2">
										<div className="flex items-center justify-between text-sm">
											<span>Uploading...</span>
											<span>{uploadProgress}%</span>
										</div>
										<Progress value={uploadProgress} />
									</div>
								)}

								<div className="space-y-3">
									<div className="flex items-center space-x-2">
										<Checkbox
											id="public"
											checked={isPublic}
											onCheckedChange={(checked) =>
												setIsPublic(checked as boolean)
											}
										/>
										<Label htmlFor="public" className="text-sm">
											Make this file public
										</Label>
									</div>

									<div className="space-y-2">
										<Label className="text-sm">
											Share with specific peers (optional)
										</Label>
										<div className="max-h-32 overflow-y-auto space-y-1">
											{peers.length === 0 ? (
												<p className="text-sm text-slate-500 text-center py-2">
													No peers available
												</p>
											) : (
												peers.map((peer) => (
													<div
														key={peer.peer_id}
														className="flex items-center space-x-2">
														<Checkbox
															id={peer.peer_id}
															checked={sharedWith.includes(peer.peer_id)}
															onCheckedChange={(checked) =>
																handlePeerSelection(
																	peer.peer_id,
																	checked as boolean
																)
															}
														/>
														<Label htmlFor={peer.peer_id} className="text-sm">
															{peer.username}
														</Label>
													</div>
												))
											)}
										</div>
									</div>
								</div>

								<div className="flex space-x-2">
									<Button
										onClick={handleUpload}
										disabled={uploading}
										className="flex-1 bg-gradient-to-r from-green-500 to-blue-600 hover:from-green-600 hover:to-blue-700">
										{uploading ? (
											uploadProgress === 100 ? (
												<>
													<Check className="w-4 h-4 mr-2" />
													Uploaded
												</>
											) : (
												"Uploading..."
											)
										) : (
											<>
												<Upload className="w-4 h-4 mr-2" />
												Upload File
											</>
										)}
									</Button>
									<Button
										variant="outline"
										onClick={onClose}
										disabled={uploading}>
										Cancel
									</Button>
								</div>
							</div>
						)}
					</CardContent>
				</Card>
			</motion.div>
		</div>
	);
}
