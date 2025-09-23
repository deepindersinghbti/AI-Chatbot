#!/usr/bin/env python3
"""
Comprehensive API Test Script for Chatbot API
Tests all endpoints and demonstrates full functionality
"""

import requests
import json
import time
from typing import Dict, Any

BASE_URL = "http://127.0.0.1:8000"

class ChatbotAPITester:
    def __init__(self):
        self.session = requests.Session()
        self.access_token = None
        self.refresh_token = None
        self.user_id = None

    def print_response(self, name: str, response: requests.Response):
        """Print formatted response"""
        print(f"\n{'='*50}")
        print(f"📡 {name}")
        print(f"{'='*50}")
        print(f"Status Code: {response.status_code}")
        try:
            print(f"Response: {json.dumps(response.json(), indent=2)}")
        except Exception:
            print(f"Response: {response.text}")

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        print("\n🧪 Testing Root Endpoint...")
        response = self.session.get(f"{BASE_URL}/")
        self.print_response("Root API", response)
        return response.status_code == 200

    def test_health_check(self):
        """Test health check endpoint"""
        print("\n🧪 Testing Health Check...")
        response = self.session.get(f"{BASE_URL}/api/health/")
        self.print_response("Health Check", response)
        return response.status_code == 200

    def test_user_registration(self):
        """Test user registration"""
        print("\n🧪 Testing User Registration...")
        data = {
            "username": f"testuser_{int(time.time())}",
            "email": f"test_{int(time.time())}@example.com",
            "password": "testpass123",
            "confirm_password": "testpass123"
        }

        response = self.session.post(
            f"{BASE_URL}/api/auth/register/",
            json=data
        )

        self.print_response("User Registration", response)

        if response.status_code == 201:
            self.access_token = response.json()['access']
            self.refresh_token = response.json()['refresh']
            self.user_id = response.json()['user']['id']
            self.session.headers.update({
                'Authorization': f'Bearer {self.access_token}'
            })
            return True
        return False

    def test_user_login(self):
        """Test user login"""
        print("\n🧪 Testing User Login...")
        # First register a user
        self.test_user_registration()

        # Now login
        login_data = {
            "username": "testuser123",  # Use existing test user
            "password": "testpass123"
        }

        response = self.session.post(
            f"{BASE_URL}/api/auth/login/",
            json=login_data
        )

        self.print_response("User Login", response)

        if response.status_code == 200:
            self.access_token = response.json()['access']
            self.session.headers.update({
                'Authorization': f'Bearer {self.access_token}'
            })
            return True
        return False

    def test_chatbot_query(self):
        """Test chatbot query endpoint"""
        print("\n🧪 Testing Chatbot Query...")
        data = {
            "message": "Hello! Can you help me understand how this API works?"
        }

        response = self.session.post(
            f"{BASE_URL}/api/chatbot/query/",
            json=data
        )

        self.print_response("Chatbot Query", response)
        return response.status_code == 200

    def test_chat_sessions(self):
        """Test chat sessions"""
        print("\n🧪 Testing Chat Sessions...")
        # Create a new session
        session_data = {
            "title": "Test Session"
        }

        response = self.session.post(
            f"{BASE_URL}/api/chat/sessions/",
            json=session_data
        )

        self.print_response("Create Chat Session", response)

        if response.status_code == 201:
            session_id = response.json()['id']

            # Get sessions list
            response = self.session.get(f"{BASE_URL}/api/chat/sessions/")
            self.print_response("List Chat Sessions", response)

            return True
        return False

    def test_documents(self):
        """Test document management"""
        print("\n🧪 Testing Document Management...")
        # Upload a test document
        document_data = {
            "title": "API Documentation",
            "content": "This is a test document for RAG functionality. It contains information about the Chatbot API endpoints and how to use them."
        }

        response = self.session.post(
            f"{BASE_URL}/api/documents/",
            json=document_data
        )

        self.print_response("Upload Document", response)

        if response.status_code == 201:
            # List documents
            response = self.session.get(f"{BASE_URL}/api/documents/")
            self.print_response("List Documents", response)

            return True
        return False

    def test_grievances(self):
        """Test grievance system"""
        print("\n🧪 Testing Grievance System...")
        # Submit a grievance
        grievance_data = {
            "subject": "Test Grievance",
            "description": "This is a test grievance to verify the system is working",
            "category": "technical",
            "priority": "medium",
            "email": "test@example.com",
            "phone": "123-456-7890"
        }

        response = self.session.post(
            f"{BASE_URL}/api/grievances/",
            json=grievance_data
        )

        self.print_response("Submit Grievance", response)

        if response.status_code == 201:
            grievance_id = response.json()['id']

            # List grievances
            response = self.session.get(f"{BASE_URL}/api/grievances/")
            self.print_response("List Grievances", response)

            return True
        return False

    def test_profile_management(self):
        """Test user profile management"""
        print("\n🧪 Testing Profile Management...")
        # Get profile
        response = self.session.get(f"{BASE_URL}/api/auth/profile/")
        self.print_response("Get Profile", response)

        if response.status_code == 200:
            # Update profile
            profile_data = {
                "phone": "555-0123",
                "address": "123 Test Street"
            }

            response = self.session.put(
                f"{BASE_URL}/api/auth/profile/",
                json=profile_data
            )

            self.print_response("Update Profile", response)
            return True
        return False

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Comprehensive API Tests...")
        print("=" * 60)

        tests = [
            ("Root Endpoint", self.test_root_endpoint),
            ("Health Check", self.test_health_check),
            ("User Login", self.test_user_login),
            ("Chatbot Query", self.test_chatbot_query),
            ("Chat Sessions", self.test_chat_sessions),
            ("Document Management", self.test_documents),
            ("Grievance System", self.test_grievances),
            ("Profile Management", self.test_profile_management),
        ]

        results = []

        for test_name, test_func in tests:
            try:
                result = test_func()
                results.append((test_name, result))
                if result:
                    print(f"✅ {test_name}: PASSED")
                else:
                    print(f"❌ {test_name}: FAILED")
            except Exception as e:
                print(f"❌ {test_name}: ERROR - {str(e)}")
                results.append((test_name, False))

        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)

        passed = sum(1 for _, result in results if result)
        total = len(results)

        for test_name, result in results:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status} - {test_name}")

        print(f"\nOverall: {passed}/{total} tests passed")

        if passed == total:
            print("🎉 All tests passed! Your API is working perfectly!")
        else:
            print("⚠️  Some tests failed. Check the output above for details.")

        return passed == total

def main():
    """Main function"""
    print("🤖 Chatbot API Comprehensive Test Suite")
    print("This script will test all major API endpoints")

    tester = ChatbotAPITester()
    success = tester.run_all_tests()

    if success:
        print("\n🎯 Your Chatbot API is fully functional!")
        print("\n📝 API Usage Examples:")
        print("1. Register: POST /api/auth/register/")
        print("2. Login: POST /api/auth/login/")
        print("3. Chat: POST /api/chatbot/query/")
        print("4. Documents: POST /api/documents/")
        print("5. Grievances: POST /api/grievances/")
        print("\n🔗 Server: http://127.0.0.1:8000/")
        print("📚 Admin: http://127.0.0.1:8000/admin/")
    else:
        print("\n🔧 Some issues found. Please check the test output above.")

if __name__ == "__main__":
    main()
