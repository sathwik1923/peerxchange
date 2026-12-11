// Temporary debugging component - add this to your dashboard or wherever you need to debug
"use client";

import React, { useState, useEffect } from "react";
import {
	JWTDebugger,
	debugCurrentToken,
	testCurrentWebSocketAuth,
} from "@/utils/jwtDebug";

export function JWTDebugPanel() {
	const [tokenInfo, setTokenInfo] = useState<any>(null);
	const [wsTestResult, setWsTestResult] = useState<any>(null);
	const [isTestingWS, setIsTestingWS] = useState(false);

	useEffect(() => {
		// Debug token on mount
		const info = debugCurrentToken();
		setTokenInfo(info);
	}, []);

	const handleTestWebSocket = async () => {
		setIsTestingWS(true);
		try {
			const result = await testCurrentWebSocketAuth();
			setWsTestResult(result);
		} catch (error) {
			console.error("WebSocket auth test failed:", error);

			if (error instanceof Error) {
				return { error: error.message };
			}
			return { error: String(error) };
		} finally {
			setIsTestingWS(false);
		}
	};

	const handleRefreshToken = () => {
		const info = debugCurrentToken();
		setTokenInfo(info);
		setWsTestResult(null);
	};

	const token =
		typeof window !== "undefined" ? localStorage.getItem("authToken") : null;

	if (!token) {
		return (
			<div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
				<h3 className="font-bold">JWT Debug Panel</h3>
				<p>No authentication token found in localStorage</p>
			</div>
		);
	}

	return (
		<div className="bg-blue-50 border border-blue-200 p-4 rounded-lg space-y-4">
			<h3 className="text-lg font-bold text-blue-800">🔍 JWT Debug Panel</h3>

			<div className="space-y-2">
				<h4 className="font-semibold">Token Information:</h4>
				<div className="bg-white p-3 rounded border font-mono text-sm">
					<p>
						<strong>Length:</strong> {token.length}
					</p>
					<p>
						<strong>Preview:</strong> {token.substring(0, 50)}...
					</p>

					{tokenInfo && (
						<>
							<p>
								<strong>Valid:</strong> {tokenInfo.valid ? "✅" : "❌"}
							</p>

							{tokenInfo.errors && tokenInfo.errors.length > 0 && (
								<div>
									<strong>Errors:</strong>
									<ul className="list-disc list-inside text-red-600">
										{tokenInfo.errors.map((error: string, index: number) => (
											<li key={index}>{error}</li>
										))}
									</ul>
								</div>
							)}

							{tokenInfo.payload && (
								<div>
									<strong>Payload:</strong>
									<pre className="bg-gray-100 p-2 rounded mt-1 text-xs overflow-x-auto">
										{JSON.stringify(tokenInfo.payload, null, 2)}
									</pre>

									{tokenInfo.payload.exp && (
										<div className="mt-2">
											<p>
												<strong>Expires:</strong>{" "}
												{new Date(
													tokenInfo.payload.exp * 1000
												).toLocaleString()}
											</p>
											<p>
												<strong>Time until expiry:</strong>{" "}
												{Math.floor(
													(tokenInfo.payload.exp * 1000 - Date.now()) / 1000
												)}{" "}
												seconds
											</p>
										</div>
									)}
								</div>
							)}
						</>
					)}
				</div>
			</div>

			<div className="space-y-2">
				<div className="flex space-x-2">
					<button
						onClick={handleRefreshToken}
						className="bg-blue-500 text-white px-3 py-1 rounded text-sm hover:bg-blue-600">
						Refresh Token Info
					</button>

					<button
						onClick={handleTestWebSocket}
						disabled={isTestingWS}
						className="bg-green-500 text-white px-3 py-1 rounded text-sm hover:bg-green-600 disabled:opacity-50">
						{isTestingWS ? "Testing..." : "Test WebSocket Auth"}
					</button>
				</div>

				{wsTestResult && (
					<div>
						<h4 className="font-semibold">WebSocket Test Result:</h4>
						<pre className="bg-white p-3 rounded border text-xs overflow-x-auto">
							{JSON.stringify(wsTestResult, null, 2)}
						</pre>

						{wsTestResult.valid === false && (
							<div className="bg-red-100 text-red-700 p-2 rounded mt-2">
								<strong>WebSocket Auth Failed:</strong> {wsTestResult.error}
							</div>
						)}

						{wsTestResult.valid === true && (
							<div className="bg-green-100 text-green-700 p-2 rounded mt-2">
								<strong>WebSocket Auth Success!</strong> Connection should work.
							</div>
						)}
					</div>
				)}
			</div>

			<div className="text-xs text-gray-600 border-t pt-2">
				<p>
					<strong>Usage:</strong> This panel helps debug JWT token issues.
				</p>
				<p>• Check if token is valid and not expired</p>
				<p>• Test WebSocket authentication endpoint</p>
				<p>• View token payload and claims</p>
			</div>
		</div>
	);
}

export default JWTDebugPanel;
