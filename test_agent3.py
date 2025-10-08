#!/usr/bin/env python3
"""Test script for Agent3 API"""

import requests
import json

def test_agent3_api():
    """Test the Agent3 API with sample data"""

    url = "http://localhost:8000/compatibility"  # Change to deployed URL when deployed

    # Test 1: Peanut allergy check
    print("🧪 Test 1: Peanut Allergy Check")
    payload = {
        "product_identifier": "20819019000744",  # Sample FSSAI from earlier
        "user_health_profile": {
            "allergies": ["peanut", "tree nuts"],
            "medical_conditions": [],
            "dietary_restrictions": [],
            "age_group": "adult",
            "pregnancy_status": False
        }
    }

    try:
        response = requests.post(url, json=payload, timeout=30)
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print("✅ Compatibility check completed!")
            assessment = result.get("compatibility_assessment", {})

            # Show simple rating first
            simple_rating = assessment.get('simple_rating', 'UNKNOWN')
            reason = assessment.get('reason', 'No reason provided')

            print(f"🍎 RATING: {simple_rating}")
            print(f"📝 REASON: {reason}")
            print(f"Safe to Consume: {assessment.get('safe_to_consume', 'unknown')}")

            if assessment.get("allergen_alerts"):
                print("🚨 Allergen Alerts:")
                for alert in assessment["allergen_alerts"][:2]:  # Show first 2
                    print(f"  - {alert.get('message', str(alert))}")

            if not assessment.get('safe_to_consume', True):
                print("⚠️  IMPORTANT: Do not consume this product!")

        else:
            error_data = response.json()
            print(f"❌ Error: {error_data}")

    except requests.exceptions.ConnectionError:
        print("🔌 Connection Error: Agent3 API not running locally. Update URL to deployed endpoint.")
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")

    print()

    # Test 2: Multiple allergies and conditions
    print("🧪 Test 2: Multiple Health Conditions")
    payload = {
        "product_identifier": "20819019000744",
        "user_health_profile": {
            "allergies": ["milk", "eggs"],
            "medical_conditions": ["diabetes", "hypertension"],
            "dietary_restrictions": ["vegetarian"],
            "age_group": "senior",
            "pregnancy_status": False
        }
    }

    try:
        response = requests.post(url, json=payload, timeout=30)
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            assessment = result.get("compatibility_assessment", {})

            print(f"Overall Suitability: {assessment.get('overall_suitability', 'unknown')}")
            print(f"Risk Level: {assessment.get('risk_level', 'unknown')}")

            alerts = assessment.get("allergen_alerts", []) + assessment.get("medical_concerns", [])
            if alerts:
                print("⚠️ Health Alerts:")
                for alert in alerts[:3]:  # Show first 3
                    print(f"  - {alert.get('message', str(alert))}")

        else:
            error_data = response.json()
            print(f"❌ Error: {error_data}")

    except requests.exceptions.ConnectionError:
        print("🔌 Connection Error: Agent3 API not running locally.")
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")

    print()

    # Test 3: Product not found
    print("🧪 Test 3: Product Not Found")
    payload = {
        "product_identifier": "99999999999999",  # Non-existent FSSAI
        "user_health_profile": {
            "allergies": ["peanut"],
            "medical_conditions": [],
            "dietary_restrictions": [],
            "age_group": "adult",
            "pregnancy_status": False
        }
    }

    try:
        response = requests.post(url, json=payload, timeout=30)
        print(f"Status: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"Result: {result.get('status', 'unknown')}")
            print(f"Message: {result.get('message', 'No message')}")

        else:
            error_data = response.json()
            print(f"❌ Error: {error_data}")

    except requests.exceptions.ConnectionError:
        print("🔌 Connection Error: Agent3 API not running locally.")
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")

if __name__ == "__main__":
    print("Testing Agent3 API - Personal Health Compatibility Checker")
    print("=" * 60)
    test_agent3_api()
    print("=" * 60)
    print("Testing complete!")