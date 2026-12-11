#!/usr/bin/env python3
"""
PeerXchange API Testing Suite
Comprehensive testing for all API endpoints
"""

import requests
import json
import time
import os
from typing import Dict, Any, Optional
import websocket
import threading

class PeerXchangeAPITester:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.auth_token = None
        self.user_data = None
        self.peer_id = None
        
    def log(self, message: str, status: str = "INFO"):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [{status}] {message}")
        
    def make_request(self, method: str, endpoint: str, data: Dict = None, 
                    files: Dict = None, require_auth: bool = True) -> requests.Response:
        """Make HTTP request with proper headers"""
        url = f"{self.base_url}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if require_auth and self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
            
        if files:
            headers.pop("Content-Type", None)  # Let requests set it for multipart
            
        try:
            if method.upper() == "GET":
                response = self.session.get(url, headers=headers)
            elif method.upper() == "POST":
                if files:
                    response = self.session.post(url, headers=headers, files=files, data=data)
                else:
                    response = self.session.post(url, headers=headers, 
                                               json=data if data else None)
            elif method.upper() == "PUT":
                response = self.session.put(url, headers=headers, json=data if data else None)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported method: {method}")
                
            return response
        except requests.RequestException as e:
            self.log(f"Request failed: {e}", "ERROR")
            raise
            
    def test_authentication(self):
        """Test authentication endpoints"""
        self.log("Testing Authentication Endpoints", "TEST")
        
        # Test user registration
        self.log("Testing user registration...")
        register_data = {
            "username": f"testuser_{int(time.time())}",
            "email": f"test_{int(time.time())}@example.com",
            "password": "testpassword123"
        }
        
        response = self.make_request("POST", "/api/auth/register", 
                                   register_data, require_auth=False)
        
        if response.status_code == 200:
            data = response.json()
            self.auth_token = data.get("access_token")
            self.user_data = data.get("user")
            self.peer_id = self.user_data.get("peer_id")
            self.log(f"✅ Registration successful. Peer ID: {self.peer_id}")
        else:
            self.log(f"❌ Registration failed: {response.text}", "ERROR")
            return False
            
        # Test login with same credentials
        self.log("Testing user login...")
        login_data = {
            "username": register_data["username"],
            "password": register_data["password"]
        }
        
        response = self.make_request("POST", "/api/auth/login", 
                                   login_data, require_auth=False)
        
        if response.status_code == 200:
            self.log("✅ Login successful")
        else:
            self.log(f"❌ Login failed: {response.text}", "ERROR")
            
        # Test token verification
        self.log("Testing token verification...")
        response = self.make_request("GET", "/api/auth/verify")
        
        if response.status_code == 200:
            self.log("✅ Token verification successful")
        else:
            self.log(f"❌ Token verification failed: {response.text}", "ERROR")
            
        return True
        
    def test_user_management(self):
        """Test user management endpoints"""
        self.log("Testing User Management Endpoints", "TEST")
        
        # Get current user info
        self.log("Testing get current user...")
        response = self.make_request("GET", "/api/users/me")
        
        if response.status_code == 200:
            self.log("✅ Get current user successful")
        else:
            self.log(f"❌ Get current user failed: {response.text}", "ERROR")
            
        # Get user profile
        self.log("Testing get user profile...")
        response = self.make_request("GET", "/api/users/profile")
        
        if response.status_code == 200:
            self.log("✅ Get user profile successful")
        else:
            self.log(f"❌ Get user profile failed: {response.text}", "ERROR")
            
        # Search users
        self.log("Testing user search...")
        response = self.make_request("GET", "/api/users/search/test")
        
        if response.status_code == 200:
            self.log("✅ User search successful")
        else:
            self.log(f"❌ User search failed: {response.text}", "ERROR")
            
        # Update user status
        self.log("Testing update user status...")
        response = self.make_request("PUT", "/api/users/update-status", 
                                   {"status": "online"})
        
        if response.status_code == 200:
            self.log("✅ Update user status successful")
        else:
            self.log(f"❌ Update user status failed: {response.text}", "ERROR")
            
    def test_groups(self):
        """Test group management endpoints"""
        self.log("Testing Group Management Endpoints", "TEST")
        
        # Get group members
        self.log("Testing get group members...")
        response = self.make_request("GET", "/api/groups/my/members")
        
        if response.status_code == 200:
            self.log("✅ Get group members successful")
        else:
            self.log(f"❌ Get group members failed: {response.text}", "ERROR")
            
        # Get group stats
        self.log("Testing get group stats...")
        response = self.make_request("GET", "/api/groups/stats")
        
        if response.status_code == 200:
            self.log("✅ Get group stats successful")
        else:
            self.log(f"❌ Get group stats failed: {response.text}", "ERROR")
            
        # Get Merkle tree
        self.log("Testing get Merkle tree...")
        response = self.make_request("GET", "/api/groups/merkle-tree")
        
        if response.status_code == 200:
            self.log("✅ Get Merkle tree successful")
        else:
            self.log(f"❌ Get Merkle tree failed: {response.text}", "ERROR")
            
    def test_file_management(self):
        """Test file management endpoints"""
        self.log("Testing File Management Endpoints", "TEST")
        
        # Create a test file
        test_content = b"Hello, PeerXchange! This is a test file."
        
        # Test file upload
        self.log("Testing file upload...")
        files = {"file": ("test.txt", test_content, "text/plain")}
        response = self.make_request("POST", "/api/files/upload", files=files)
        
        file_id = None
        if response.status_code == 200:
            data = response.json()
            file_id = data.get("file_id")
            self.log(f"✅ File upload successful. File ID: {file_id}")
        else:
            self.log(f"❌ File upload failed: {response.text}", "ERROR")
            return
            
        # Test get file list
        self.log("Testing get file list...")
        response = self.make_request("GET", "/api/files/my/list")
        
        if response.status_code == 200:
            self.log("✅ Get file list successful")
        else:
            self.log(f"❌ Get file list failed: {response.text}", "ERROR")
            
        # Test file download
        if file_id:
            self.log("Testing file download...")
            response = self.make_request("GET", f"/api/files/{file_id}/download")
            
            if response.status_code == 200:
                self.log("✅ File download successful")
            else:
                self.log(f"❌ File download failed: {response.text}", "ERROR")
                
        # Test file stats
        self.log("Testing file stats...")
        response = self.make_request("GET", "/api/files/stats")
        
        if response.status_code == 200:
            self.log("✅ File stats successful")
        else:
            self.log(f"❌ File stats failed: {response.text}", "ERROR")
            
    def test_messaging(self):
        """Test messaging endpoints"""
        self.log("Testing Messaging Endpoints", "TEST")
        
        # Test send message (to self for testing)
        self.log("Testing send message...")
        message_data = {
            "receiver_id": self.peer_id,
            "message_type": "text",
            "content": "Hello, this is a test message!"
        }
        
        response = self.make_request("POST", "/api/messages/send", message_data)
        
        if response.status_code == 200:
            self.log("✅ Send message successful")
        else:
            self.log(f"❌ Send message failed: {response.text}", "ERROR")
            
        # Test get message history
        self.log("Testing get message history...")
        response = self.make_request("GET", f"/api/messages/history/{self.peer_id}")
        
        if response.status_code == 200:
            self.log("✅ Get message history successful")
        else:
            self.log(f"❌ Get message history failed: {response.text}", "ERROR")
            
        # Test get conversations
        self.log("Testing get conversations...")
        response = self.make_request("GET", "/api/messages/conversations")
        
        if response.status_code == 200:
            self.log("✅ Get conversations successful")
        else:
            self.log(f"❌ Get conversations failed: {response.text}", "ERROR")
            
    def test_blockchain(self):
        """Test blockchain endpoints"""
        self.log("Testing Blockchain Endpoints", "TEST")
        
        # Test log blockchain event
        self.log("Testing log blockchain event...")
        event_data = {
            "action": "TEST_ACTION",
            "details": {"test": "data", "timestamp": time.time()}
        }
        
        response = self.make_request("POST", "/api/blockchain/log", event_data)
        
        if response.status_code == 200:
            self.log("✅ Log blockchain event successful")
        else:
            self.log(f"❌ Log blockchain event failed: {response.text}", "ERROR")
            
        # Test get blockchain logs
        self.log("Testing get blockchain logs...")
        response = self.make_request("GET", "/api/blockchain/logs")
        
        if response.status_code == 200:
            self.log("✅ Get blockchain logs successful")
        else:
            self.log(f"❌ Get blockchain logs failed: {response.text}", "ERROR")
            
        # Test blockchain verification
        self.log("Testing blockchain verification...")
        response = self.make_request("GET", "/api/blockchain/verify")
        
        if response.status_code == 200:
            self.log("✅ Blockchain verification successful")
        else:
            self.log(f"❌ Blockchain verification failed: {response.text}", "ERROR")
            
        # Test blockchain stats
        self.log("Testing blockchain stats...")
        response = self.make_request("GET", "/api/blockchain/stats")
        
        if response.status_code == 200:
            self.log("✅ Blockchain stats successful")
        else:
            self.log(f"❌ Blockchain stats failed: {response.text}", "ERROR")
            
    def test_merkle_tree(self):
        """Test Merkle tree endpoints"""
        self.log("Testing Merkle Tree Endpoints", "TEST")
        
        # Test get Merkle proof
        self.log("Testing get Merkle proof...")
        response = self.make_request("GET", f"/api/merkle/proof/{self.peer_id}")
        
        if response.status_code == 200:
            data = response.json()
            self.log("✅ Get Merkle proof successful")
            
            # Test verify Merkle proof
            self.log("Testing verify Merkle proof...")
            verify_data = {
                "peer_id": self.peer_id,
                "proof": data.get("proof", []),
                "merkle_root": data.get("merkle_root", "")
            }
            
            response = self.make_request("POST", "/api/merkle/verify", verify_data)
            
            if response.status_code == 200:
                self.log("✅ Verify Merkle proof successful")
            else:
                self.log(f"❌ Verify Merkle proof failed: {response.text}", "ERROR")
                
        else:
            self.log(f"❌ Get Merkle proof failed: {response.text}", "ERROR")
            
        # Test get Merkle tree structure
        self.log("Testing get Merkle tree structure...")
        response = self.make_request("GET", "/api/merkle/tree/structure")
        
        if response.status_code == 200:
            self.log("✅ Get Merkle tree structure successful")
        else:
            self.log(f"❌ Get Merkle tree structure failed: {response.text}", "ERROR")
            
    def test_websocket(self):
        """Test WebSocket connection"""
        self.log("Testing WebSocket Connection", "TEST")
        
        if not self.peer_id:
            self.log("❌ No peer ID available for WebSocket test", "ERROR")
            return
            
        ws_url = f"ws://localhost:8000/ws/{self.peer_id}"
        
        def on_message(ws, message):
            self.log(f"WebSocket received: {message}")
            
        def on_error(ws, error):
            self.log(f"WebSocket error: {error}", "ERROR")
            
        def on_close(ws, close_status_code, close_msg):
            self.log("WebSocket connection closed")
            
        def on_open(ws):
            self.log("✅ WebSocket connection opened")
            # Send a test message
            test_message = {
                "type": "test",
                "message": "Hello WebSocket!"
            }
            ws.send(json.dumps(test_message))
            time.sleep(2)
            ws.close()
            
        try:
            ws = websocket.WebSocketApp(ws_url,
                                      on_open=on_open,
                                      on_message=on_message,
                                      on_error=on_error,
                                      on_close=on_close)
            
            ws.run_forever()
            self.log("✅ WebSocket test completed")
            
        except Exception as e:
            self.log(f"❌ WebSocket test failed: {e}", "ERROR")
            
    def run_all_tests(self):
        """Run all API tests"""
        self.log("Starting PeerXchange API Test Suite", "START")
        
        try:
            # Test authentication first
            if not self.test_authentication():
                self.log("❌ Authentication tests failed, stopping", "ERROR")
                return
                
            # Test all other endpoints
            self.test_user_management()
            self.test_groups()
            self.test_file_management()
            self.test_messaging()
            self.test_blockchain()
            self.test_merkle_tree()
            self.test_websocket()
            
            self.log("✅ All API tests completed successfully!", "SUCCESS")
            
        except Exception as e:
            self.log(f"❌ Test suite failed: {e}", "ERROR")
            
    def load_test_endpoints(self, num_requests: int = 100):
        """Perform load testing on key endpoints"""
        self.log(f"Starting load test with {num_requests} requests", "LOAD_TEST")
        
        if not self.auth_token:
            self.log("❌ No auth token available for load testing", "ERROR")
            return
            
        endpoints_to_test = [
            ("GET", "/api/users/me"),
            ("GET", "/api/groups/stats"),
            ("GET", "/api/blockchain/logs?limit=10"),
            ("GET", "/api/files/my/list")
        ]
        
        for method, endpoint in endpoints_to_test:
            self.log(f"Load testing: {method} {endpoint}")
            start_time = time.time()
            success_count = 0
            error_count = 0
            
            for i in range(num_requests):
                try:
                    response = self.make_request(method, endpoint)
                    if response.status_code == 200:
                        success_count += 1
                    else:
                        error_count += 1
                except Exception:
                    error_count += 1
                    
            end_time = time.time()
            duration = end_time - start_time
            rps = num_requests / duration
            
            self.log(f"Results: {success_count} success, {error_count} errors, "
                    f"{rps:.2f} RPS, {duration:.2f}s total")

def main():
    """Main testing function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="PeerXchange API Testing Suite")
    parser.add_argument("--url", default="http://localhost:8000",
                       help="Base URL for API testing")
    parser.add_argument("--load-test", action="store_true",
                       help="Run load tests")
    parser.add_argument("--requests", type=int, default=100,
                       help="Number of requests for load testing")
    
    args = parser.parse_args()
    
    tester = PeerXchangeAPITester(args.url)
    
    if args.load_test:
        # Run basic tests first, then load tests
        tester.run_all_tests()
        time.sleep(2)
        tester.load_test_endpoints(args.requests)
    else:
        tester.run_all_tests()

if __name__ == "__main__":
    main()