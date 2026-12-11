"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Plus, Users } from "lucide-react";
import { GroupCreation } from "./GroupCreation";

interface Group {
	group_id: string;
	group_name: string;
	description: string;
	member_count: number;
	is_active: boolean;
	created_at: string;
}

interface GroupListProps {
	searchQuery?: string;
	groups?: Group[];
	onGroupSelect?: (group: Group) => void;
}

export function GroupList({
	searchQuery = "",
	groups = [],
	onGroupSelect = () => {},
}: GroupListProps) {
	const [showCreateGroup, setShowCreateGroup] = useState(false);

	const filteredGroups = groups.filter((group) =>
		group.group_name.toLowerCase().includes(searchQuery.toLowerCase())
	);

	if (showCreateGroup) {
		return <GroupCreation onClose={() => setShowCreateGroup(false)} />;
	}

	return (
		<div className="h-full flex flex-col">
			<div className="p-4 border-b border-slate-200 dark:border-slate-700">
				<Button
					onClick={() => setShowCreateGroup(true)}
					className="w-full bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700">
					<Plus className="w-4 h-4 mr-2" />
					Create Group
				</Button>
			</div>

			<div className="flex-1 overflow-y-auto">
				{filteredGroups.length === 0 ? (
					<div className="p-4 h-full flex items-center justify-center">
						<div className="text-center">
							<Users className="w-12 h-12 text-slate-400 mx-auto mb-4" />
							<p className="text-slate-600 dark:text-slate-400">
								{searchQuery ? "No groups found" : "No groups yet"}
							</p>
							<p className="text-sm text-slate-500">
								{searchQuery
									? "Try a different search term"
									: "Create or join a group to get started"}
							</p>
						</div>
					</div>
				) : (
					<div className="p-4 space-y-2">
						{filteredGroups.map((group, index) => (
							<motion.div
								key={group.group_id}
								initial={{ opacity: 0, y: 20 }}
								animate={{ opacity: 1, y: 0 }}
								transition={{ delay: index * 0.05 }}
								className="p-3 rounded-lg hover:bg-slate-50 dark:hover:bg-slate-700 cursor-pointer transition-all duration-200"
								onClick={() => onGroupSelect(group)}>
								<div className="flex items-center space-x-3">
									<Avatar className="w-12 h-12">
										<AvatarFallback className="bg-gradient-to-r from-green-500 to-blue-600 text-white">
											{group.group_name.substring(0, 2).toUpperCase()}
										</AvatarFallback>
									</Avatar>
									<div className="flex-1 min-w-0">
										<div className="flex items-center justify-between">
											<h3 className="font-semibold text-slate-900 dark:text-white truncate">
												{group.group_name}
											</h3>
											<Badge
												variant={group.is_active ? "default" : "secondary"}>
												{group.is_active ? "Active" : "Inactive"}
											</Badge>
										</div>
										<p className="text-sm text-slate-600 dark:text-slate-400 truncate">
											{group.member_count} members • {group.description}
										</p>
										<p className="text-xs text-slate-500">
											Created {new Date(group.created_at).toLocaleDateString()}
										</p>
									</div>
								</div>
							</motion.div>
						))}
					</div>
				)}
			</div>
		</div>
	);
}
