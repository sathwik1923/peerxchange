// JWT Debug Helper - Add this to your utils folder

interface JWTPayload {
	sub?: string;
	peer_id?: string;
	exp?: number;
	iat?: number;
	[key: string]: any;
}

export class JWTDebugger {
	static decodeToken(token: string): JWTPayload | null {
		try {
			// Split the JWT token
			const parts = token.split(".");
			if (parts.length !== 3) {
				console.error(
					"Invalid JWT format: should have 3 parts separated by dots"
				);
				return null;
			}

			// Decode the payload (second part)
			const payload = parts[1];

			// Add padding if needed
			const paddedPayload =
				payload + "=".repeat((4 - (payload.length % 4)) % 4);

			// Decode base64
			const decodedPayload = atob(paddedPayload);

			// Parse JSON
			const parsed = JSON.parse(decodedPayload);

			return parsed;
		} catch (error) {
			console.error("Failed to decode JWT token:", error);
			return null;
		}
	}

	static validateToken(token: string): {
		valid: boolean;
		errors: string[];
		payload?: JWTPayload;
	} {
		const errors: string[] = [];

		if (!token) {
			errors.push("Token is empty or null");
			return { valid: false, errors };
		}

		if (!token.startsWith("eyJ")) {
			errors.push("Token does not appear to be a JWT (should start with eyJ)");
		}

		const parts = token.split(".");
		if (parts.length !== 3) {
			errors.push(
				`Invalid JWT structure: has ${parts.length} parts instead of 3`
			);
			return { valid: false, errors };
		}

		const payload = this.decodeToken(token);
		if (!payload) {
			errors.push("Failed to decode token payload");
			return { valid: false, errors };
		}

		// Check required fields
		if (!payload.sub) {
			errors.push('Missing "sub" (subject) field in token');
		}

		if (!payload.peer_id) {
			errors.push('Missing "peer_id" field in token');
		}

		if (!payload.exp) {
			errors.push('Missing "exp" (expiration) field in token');
		} else {
			const now = Math.floor(Date.now() / 1000);
			if (payload.exp < now) {
				errors.push(`Token expired: exp=${payload.exp}, now=${now}`);
			}
		}

		if (!payload.iat) {
			errors.push('Missing "iat" (issued at) field in token');
		}

		return {
			valid: errors.length === 0,
			errors,
			payload,
		};
	}

	static logTokenInfo(token: string, context = "Token Debug") {
		console.group(`🔍 ${context}`);

		const validation = this.validateToken(token);

		console.log("Token length:", token?.length || 0);
		console.log("Token preview:", token?.substring(0, 50) + "...");
		console.log("Valid:", validation.valid);

		if (validation.errors.length > 0) {
			console.error("Validation errors:", validation.errors);
		}

		if (validation.payload) {
			console.log("Payload:", validation.payload);

			if (validation.payload.exp) {
				const expDate = new Date(validation.payload.exp * 1000);
				const now = new Date();
				console.log("Expires at:", expDate.toISOString());
				console.log(
					"Time until expiry:",
					Math.floor((expDate.getTime() - now.getTime()) / 1000),
					"seconds"
				);
			}
		}

		console.groupEnd();

		return validation;
	}

	// Test WebSocket auth endpoint
	static async testWebSocketAuth(
		peerId: string,
		token: string,
		apiUrl?: string
	): Promise<any> {
		const baseUrl =
			apiUrl || process.env.REACT_APP_API_URL || "http://localhost:8000";
		const testUrl = `${baseUrl}/api/ws/test-auth/${peerId}?token=${encodeURIComponent(
			token
		)}`;

		console.log(
			"Testing WebSocket auth at:",
			testUrl.replace(token, "***TOKEN***")
		);

		try {
			const response = await fetch(testUrl, {
				method: "GET",
				headers: {
					Authorization: `Bearer ${token}`,
					"Content-Type": "application/json",
				},
			});

			const result = await response.json();

			console.group("🔧 WebSocket Auth Test Result");
			console.log("Status:", response.status);
			console.log("Response:", result);
			console.groupEnd();

			return result;
		} catch (error) {
			console.error("WebSocket auth test failed:", error);

			if (error instanceof Error) {
				return { error: error.message };
			}
			return { error: String(error) };
		}
	}
}

// Usage examples:
export function debugCurrentToken() {
	const token = localStorage.getItem("authToken");
	if (token) {
		return JWTDebugger.logTokenInfo(token, "Current Auth Token");
	} else {
		console.error("No auth token found in localStorage");
		return null;
	}
}

export async function testCurrentWebSocketAuth() {
	const token = localStorage.getItem("authToken");
	if (!token) {
		console.error("No auth token found");
		return;
	}

	const payload = JWTDebugger.decodeToken(token);
	if (!payload?.peer_id) {
		console.error("No peer_id found in token");
		return;
	}

	return await JWTDebugger.testWebSocketAuth(payload.peer_id, token);
}

// Add to window for easy debugging in browser console
if (typeof window !== "undefined") {
	(window as any).debugJWT = {
		debugCurrentToken,
		testCurrentWebSocketAuth,
		JWTDebugger,
	};
}
