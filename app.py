#!/usr/bin/env python3
"""
Agent 3 - Personal Health Compatibility Checker
Matches user's health profile with product health analysis reports from Supabase
"""

import os
import json
from flask import Flask, request, jsonify
from supabase import create_client, Client
from dotenv import load_dotenv
from typing import Dict, List, Optional

# Load environment variables
load_dotenv()

# Initialize Supabase client
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_ANON_KEY environment variables are required")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)

# Initialize Flask app
app = Flask(__name__)

class HealthCompatibilityChecker:
    """Agent 3 - Checks if a product is safe for a user based on their health profile"""

    def __init__(self):
        self.supabase = supabase

    def check_product_compatibility(self, product_identifier: str, user_health_profile: Dict) -> Dict:
        """
        Check if a product is compatible with user's health profile

        Args:
            product_identifier: FSSAI number or batch ID
            user_health_profile: User's allergies and health conditions

        Returns:
            Compatibility assessment
        """
        # Get health analysis report from Supabase
        health_report = self._get_health_report(product_identifier)

        if not health_report:
            return {
                "status": "error",
                "message": f"No health analysis report found for product: {product_identifier}",
                "compatibility": "unknown"
            }

        # Analyze compatibility
        compatibility_result = self._analyze_compatibility(health_report, user_health_profile)

        return {
            "status": "success",
            "product_identifier": product_identifier,
            "health_report_found": True,
            "user_health_profile": user_health_profile,
            "compatibility_assessment": compatibility_result,
            "product_summary": self._summarize_product(health_report)
        }

    def _get_health_report(self, product_identifier: str) -> Optional[Dict]:
        """Get health analysis report from Supabase"""
        try:
            # Try to find by FSSAI first (try both string and numeric)
            result = self.supabase.table('health_analysis_reports').select('*').eq('fssai_license', product_identifier).execute()

            # If no results and product_identifier looks like a number, try numeric search
            if not result.data and product_identifier.isdigit():
                try:
                    numeric_id = int(product_identifier)
                    result = self.supabase.table('health_analysis_reports').select('*').eq('fssai_license', numeric_id).execute()
                except ValueError:
                    pass

            if not result.data:
                # Try to find by batch ID
                result = self.supabase.table('health_analysis_reports').select('*').eq('batch_id', product_identifier).execute()

            if result.data:
                # Return the most recent report
                return sorted(result.data, key=lambda x: x.get('created_at', ''), reverse=True)[0]

            return None

        except Exception as e:
            print(f"Error fetching health report: {str(e)}")
            return None

    def _analyze_compatibility(self, health_report: Dict, user_profile: Dict) -> Dict:
        """Analyze compatibility between product and user health profile"""

        compatibility = {
            "overall_suitability": "safe",
            "risk_level": "low",
            "warnings": [],
            "recommendations": [],
            "allergen_alerts": [],
            "medical_concerns": [],
            "safe_to_consume": True
        }

        # Extract product health data
        product_data = health_report.get('comprehensive_health_analysis_report', {})
        product_suitability = product_data.get('product_suitability', {})
        allergen_info = product_data.get('allergen_information', {})
        health_warnings = product_data.get('health_warnings_and_risks', {})

        # Get user's health conditions
        user_allergies = user_profile.get('allergies', [])
        user_conditions = user_profile.get('medical_conditions', [])
        user_dietary_restrictions = user_profile.get('dietary_restrictions', [])
        user_age_group = user_profile.get('age_group', 'adult')
        user_pregnancy_status = user_profile.get('pregnancy_status', False)

        # Check allergen compatibility
        declared_allergens = allergen_info.get('declared_allergens', [])
        user_allergen_matches = []

        for user_allergy in user_allergies:
            user_allergy_lower = user_allergy.lower().strip()
            for product_allergen in declared_allergens:
                product_allergen_lower = product_allergen.lower().strip()

                # Check for matches
                if (user_allergy_lower in product_allergen_lower or
                    product_allergen_lower in user_allergy_lower or
                    self._are_allergens_related(user_allergy_lower, product_allergen_lower)):

                    user_allergen_matches.append({
                        "user_allergy": user_allergy,
                        "product_allergen": product_allergen,
                        "severity": "high"
                    })

                    compatibility["allergen_alerts"].append({
                        "allergen": product_allergen,
                        "user_condition": user_allergy,
                        "message": f"Product contains {product_allergen} - severe allergic reaction risk"
                    })

        # Check medical condition compatibility
        not_recommended_for = product_suitability.get('not_recommended_for', [])
        medical_conditions_to_avoid = product_suitability.get('medical_conditions_to_avoid', [])

        for condition in user_conditions + medical_conditions_to_avoid:
            condition_lower = condition.lower().strip()
            for restriction in not_recommended_for:
                restriction_lower = restriction.lower().strip()
                if condition_lower in restriction_lower or restriction_lower in condition_lower:
                    compatibility["medical_concerns"].append({
                        "condition": condition,
                        "reason": restriction,
                        "severity": "high"
                    })

        # Check dietary restrictions
        dietary_considerations = product_data.get('special_dietary_considerations', {})

        for restriction in user_dietary_restrictions:
            restriction_lower = restriction.lower().strip()

            if restriction_lower == 'vegan' and not dietary_considerations.get('vegan_suitable', True):
                compatibility["warnings"].append("Not suitable for vegan diet")
            elif restriction_lower == 'vegetarian' and not dietary_considerations.get('vegetarian_suitable', True):
                compatibility["warnings"].append("Not suitable for vegetarian diet")
            elif restriction_lower == 'halal' and not dietary_considerations.get('halal_suitable', True):
                compatibility["warnings"].append("Not certified halal")
            elif restriction_lower == 'kosher' and not dietary_considerations.get('kosher_suitable', True):
                compatibility["warnings"].append("Not certified kosher")

        # Check age-specific concerns
        suitable_age_groups = product_suitability.get('suitable_age_groups', [])
        if user_age_group == 'child' and 'children' not in ' '.join(suitable_age_groups).lower():
            compatibility["warnings"].append("Not specifically recommended for children")
        elif user_age_group == 'senior' and 'seniors' not in ' '.join(suitable_age_groups).lower():
            compatibility["warnings"].append("Check with healthcare provider for seniors")

        # Check pregnancy concerns
        if user_pregnancy_status:
            critical_warnings = health_warnings.get('critical_warnings', [])
            if any('lead' in str(w).lower() or 'mercury' in str(w).lower() for w in critical_warnings):
                compatibility["medical_concerns"].append({
                    "condition": "pregnancy",
                    "reason": "Elevated heavy metal levels detected",
                    "severity": "critical"
                })

        # Determine overall suitability with simple ratings
        if compatibility["allergen_alerts"] or compatibility["medical_concerns"]:
            compatibility["simple_rating"] = "VERY BAD"
            compatibility["reason"] = "Contains allergens or ingredients that conflict with your health conditions"
            compatibility["overall_suitability"] = "unsafe"
            compatibility["risk_level"] = "high"
            compatibility["safe_to_consume"] = False

        elif compatibility["warnings"]:
            compatibility["simple_rating"] = "BAD"
            compatibility["reason"] = "May cause mild reactions or not ideal for your health profile"
            compatibility["overall_suitability"] = "caution"
            compatibility["risk_level"] = "medium"
            compatibility["safe_to_consume"] = True

        else:
            # Check if product has any health concerns at all
            critical_warnings = health_warnings.get('critical_warnings', [])
            moderate_warnings = health_warnings.get('moderate_warnings', [])

            if critical_warnings:
                compatibility["simple_rating"] = "GOOD"
                compatibility["reason"] = "Generally safe but has some health warnings to consider"
            elif moderate_warnings:
                compatibility["simple_rating"] = "VERY GOOD"
                compatibility["reason"] = "Safe with minor considerations"
            else:
                compatibility["simple_rating"] = "VERY GOOD"
                compatibility["reason"] = "Excellent match for your health profile"

            compatibility["overall_suitability"] = "safe"
            compatibility["risk_level"] = "low"
            compatibility["safe_to_consume"] = True

        return compatibility

    def _are_allergens_related(self, allergen1: str, allergen2: str) -> bool:
        """Check if two allergens are related (e.g., milk and dairy)"""
        related_groups = {
            'milk': ['milk', 'dairy', 'lactose', 'casein', 'whey'],
            'eggs': ['egg', 'eggs', 'albumin', 'lecithin'],
            'peanuts': ['peanut', 'peanuts', 'groundnut', 'arachis'],
            'tree_nuts': ['almond', 'walnut', 'cashew', 'pistachio', 'hazelnut', 'pecan', 'macadamia'],
            'wheat': ['wheat', 'flour', 'gluten', 'bread', 'pasta'],
            'soy': ['soy', 'soya', 'soybean', 'tofu', 'tempeh'],
            'fish': ['fish', 'salmon', 'tuna', 'cod', 'sardine'],
            'shellfish': ['shrimp', 'crab', 'lobster', 'clam', 'oyster', 'scallop'],
            'sesame': ['sesame', 'tahini', 'halva']
        }

        for group, allergens in related_groups.items():
            if allergen1 in allergens and allergen2 in allergens:
                return True

        return False

    def _summarize_product(self, health_report: Dict) -> Dict:
        """Create a summary of the product from health report"""
        report = health_report.get('comprehensive_health_analysis_report', {})
        metadata = health_report

        return {
            "product_name": metadata.get('batch_id', 'Unknown Product'),
            "fssai_license": metadata.get('fssai_license', 'Unknown'),
            "overall_health_rating": report.get('overall_health_rating', 'Unknown'),
            "key_allergens": report.get('allergen_information', {}).get('declared_allergens', []),
            "manufactured_by": metadata.get('producer_name', 'Unknown'),
            "analysis_date": metadata.get('processing_timestamp', 'Unknown')
        }

# Initialize the checker
checker = HealthCompatibilityChecker()

@app.route('/', methods=['GET'])
def home():
    """Root endpoint"""
    return jsonify({
        "message": "Welcome to Sadapurne Agent3 API",
        "version": "1.0.0",
        "description": "Personal Health Compatibility Checker - matches user health profiles with product safety analysis",
        "endpoints": {
            "health": "GET /health",
            "check_compatibility": "POST /compatibility"
        },
        "request_format": {
            "product_identifier": "FSSAI number or batch ID (string)",
            "user_health_profile": {
                "allergies": ["peanut", "milk"],
                "medical_conditions": ["diabetes", "hypertension"],
                "dietary_restrictions": ["vegan", "halal"],
                "age_group": "adult|child|senior",
                "pregnancy_status": "boolean"
            }
        }
    }), 200

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "message": "Agent3 API is running"}), 200

@app.route('/compatibility', methods=['POST'])
def check_compatibility():
    """Check product compatibility with user health profile"""
    try:
        # Get JSON data from request
        data = request.get_json()

        # Validate required fields
        if 'product_identifier' not in data:
            return jsonify({
                "status": "failed",
                "stage": "input_validation",
                "message": "Missing required field: product_identifier"
            }), 400

        if 'user_health_profile' not in data:
            return jsonify({
                "status": "failed",
                "stage": "input_validation",
                "message": "Missing required field: user_health_profile"
            }), 400

        product_identifier = data['product_identifier']
        user_health_profile = data['user_health_profile']

        # Validate user_health_profile structure
        if not isinstance(user_health_profile, dict):
            return jsonify({
                "status": "failed",
                "stage": "input_validation",
                "message": "user_health_profile must be a dictionary"
            }), 400

        # Check compatibility
        result = checker.check_product_compatibility(product_identifier, user_health_profile)

        return jsonify(result), 200

    except Exception as e:
        return jsonify({
            "status": "failed",
            "stage": "server_error",
            "message": f"Internal server error: {str(e)}"
        }), 500

if __name__ == '__main__':
    # Run the Flask app
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8000)), debug=False)