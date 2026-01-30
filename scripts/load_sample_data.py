#!/usr/bin/env python3
"""
Sample Data Loader for RAG System

This script loads sample government scheme documents into the Qdrant RAG system
for testing and demonstration purposes.

Usage:
    python scripts/load_sample_data.py
"""
import asyncio
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.memory.hybrid_qdrant import get_rag_system

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sample government scheme documents
SAMPLE_DOCUMENTS = [
    {
        "content": """
PM-JAY (Pradhan Mantri Jan Arogya Yojana) is India's largest health insurance scheme.
It provides health coverage of up to ₹5 lakh per family per year for secondary and tertiary care hospitalization.

Eligibility:
- Families identified through Socio-Economic Caste Census (SECC) 2011
- Rural families: Automatically included if they fall under deprivation criteria
- Urban families: Based on occupational criteria (11 defined categories)

Coverage:
- Over 1,350 medical procedures covered
- Pre-existing conditions covered from day one
- No cap on family size or age
- Cashless treatment at empaneled hospitals

Benefits:
- Free treatment at public and private empaneled hospitals
- Coverage for pre and post-hospitalization expenses
- Transportation allowance up to ₹1,000 per hospitalization
- No premium payment required

How to Apply:
1. Check eligibility at official PM-JAY website
2. Visit nearest Common Service Center (CSC)
3. Provide Aadhaar card and family details
4. Get Ayushman Bharat card issued
5. Use card at any empaneled hospital
        """,
        "source": "PM-JAY-Guidelines-2024.pdf",
        "metadata": {
            "scheme_type": "health_insurance",
            "ministry": "Ministry of Health and Family Welfare",
            "year": 2024,
            "page": 1
        }
    },
    {
        "content": """
Ayushman Bharat Digital Mission (ABDM) is a flagship initiative to create a digital health ecosystem.

Key Components:
1. Health ID: Unique digital health identity for every citizen
2. Healthcare Professionals Registry (HPR): Repository of doctors, nurses, and other healthcare workers
3. Healthcare Facilities Registry (HFR): Repository of health facilities
4. Personal Health Records (PHR): Digital health records for individuals

Benefits:
- Seamless access to health services
- Reduced paperwork and documentation
- Better coordination between healthcare providers
- Improved health outcomes through data-driven insights

How to Get Health ID:
1. Visit ABDM website or mobile app
2. Provide Aadhaar number or mobile number
3. Complete OTP verification
4. Create Health ID with unique username
5. Link existing health records

Privacy and Security:
- Data stored securely with encryption
- User consent required for data sharing
- Right to access, modify, and delete health data
- Compliance with data protection regulations
        """,
        "source": "ABDM-Implementation-Guide.pdf",
        "metadata": {
            "scheme_type": "digital_health",
            "ministry": "Ministry of Health and Family Welfare",
            "year": 2024,
            "page": 3
        }
    },
    {
        "content": """
Consumer Protection Act 2019 provides comprehensive protection to consumers against unfair trade practices.

Key Provisions:
- Establishment of Central Consumer Protection Authority (CCPA)
- Three-tier quasi-judicial mechanism for dispute resolution
- Product liability provisions for manufacturers and service providers
- Penalties for misleading advertisements

Consumer Rights:
1. Right to Safety: Protection against hazardous goods and services
2. Right to Information: Access to information about quality, quantity, potency, purity, standard and price
3. Right to Choose: Access to variety of goods and services at competitive prices
4. Right to be Heard: Representation in consumer forums
5. Right to Redressal: Compensation for deficiency in goods or services
6. Right to Consumer Education: Awareness about consumer rights and responsibilities

Complaint Process:
1. File complaint within 2 years of cause of action
2. District Consumer Disputes Redressal Commission (up to ₹1 crore)
3. State Consumer Disputes Redressal Commission (₹1 crore to ₹10 crore)
4. National Consumer Disputes Redressal Commission (above ₹10 crore)

E-filing:
- Online complaint filing through e-Daakhil portal
- Digital signatures accepted
- Reduced paperwork and faster processing
        """,
        "source": "Consumer-Protection-Act-2019.pdf",
        "metadata": {
            "scheme_type": "consumer_protection",
            "ministry": "Ministry of Consumer Affairs, Food and Public Distribution",
            "year": 2019,
            "page": 5
        }
    },
    {
        "content": """
Pradhan Mantri Kisan Samman Nidhi (PM-KISAN) is a central sector scheme providing income support to farmers.

Scheme Details:
- Financial benefit of ₹6,000 per year to eligible farmer families
- Amount transferred in three equal installments of ₹2,000 each
- Direct Benefit Transfer (DBT) to bank accounts
- Launched on 24th February 2019

Eligibility Criteria:
- Small and marginal farmer families owning cultivable land
- Land ownership records as per revenue records
- Exclusions: Institutional landholders, farmers holding constitutional posts, income tax payees

Required Documents:
- Aadhaar card (mandatory)
- Bank account details
- Land ownership documents
- Mobile number for SMS updates

Application Process:
1. Visit PM-KISAN portal or Common Service Center
2. Fill application form with required details
3. Upload necessary documents
4. Submit application for verification
5. Receive confirmation and installment details

Benefits Received:
- Over 11 crore farmers benefited
- More than ₹2.6 lakh crore disbursed
- Direct transfer reduces corruption
- Timely financial support for agricultural activities
        """,
        "source": "PM-KISAN-Scheme-Details.pdf",
        "metadata": {
            "scheme_type": "farmer_support",
            "ministry": "Ministry of Agriculture and Farmers Welfare",
            "year": 2024,
            "page": 2
        }
    },
    {
        "content": """
Mahatma Gandhi National Rural Employment Guarantee Act (MGNREGA) guarantees 100 days of wage employment.

Key Features:
- Legal guarantee of 100 days of employment per rural household
- Demand-driven scheme - work provided within 15 days of application
- Unemployment allowance if work not provided
- Equal wages for men and women
- Focus on water conservation, drought proofing, and rural infrastructure

Eligibility:
- Adult members of rural households
- Willing to do unskilled manual work
- Must register with Gram Panchayat

Work Categories:
1. Water conservation and water harvesting
2. Drought proofing including afforestation
3. Irrigation canals and minor irrigation works
4. Provision of irrigation facility to SC/ST/BPL families
5. Renovation of traditional water bodies
6. Land development works
7. Rural connectivity roads
8. Any other work approved by Ministry of Rural Development

Wage Rates (2024):
- Varies by state (₹209 to ₹374 per day)
- Revised annually based on Consumer Price Index
- Payment within 15 days of work completion

Application Process:
1. Apply to Gram Panchayat with job card
2. Work allocated within 15 days
3. Muster roll maintenance for attendance
4. Wage payment through bank/post office account
        """,
        "source": "MGNREGA-Guidelines-2024.pdf",
        "metadata": {
            "scheme_type": "employment_guarantee",
            "ministry": "Ministry of Rural Development",
            "year": 2024,
            "page": 7
        }
    },
    {
        "content": """
Pradhan Mantri Awas Yojana (PMAY) aims to provide affordable housing for all by 2022.

Two Components:
1. PMAY-Urban (PMAY-U): For urban areas
2. PMAY-Gramin (PMAY-G): For rural areas

PMAY-Urban Verticals:
- In-Situ Slum Redevelopment (ISSR)
- Credit Linked Subsidy Scheme (CLSS)
- Affordable Housing in Partnership (AHP)
- Beneficiary-led Individual House Construction/Enhancement (BLC-IHC)

Eligibility (Urban):
- Economically Weaker Section (EWS): Annual income up to ₹3 lakh
- Lower Income Group (LIG): Annual income ₹3-6 lakh
- Middle Income Group (MIG-I): Annual income ₹6-12 lakh
- Middle Income Group (MIG-II): Annual income ₹12-18 lakh

Subsidy Structure:
- EWS/LIG: Interest subsidy up to ₹2.67 lakh
- MIG-I: Interest subsidy up to ₹2.35 lakh
- MIG-II: Interest subsidy up to ₹2.30 lakh

PMAY-Gramin Features:
- Unit assistance of ₹1.20 lakh in plain areas
- Unit assistance of ₹1.30 lakh in hilly/difficult areas
- Additional support for toilet construction
- Convergence with other schemes (MGNREGA, SBM-G)

Application Process:
1. Apply online through PMAY portal
2. Document verification by implementing agency
3. Beneficiary selection through transparent process
4. Subsidy disbursement in installments
5. Construction monitoring and quality checks
        """,
        "source": "PMAY-Implementation-Manual.pdf",
        "metadata": {
            "scheme_type": "housing",
            "ministry": "Ministry of Housing and Urban Affairs",
            "year": 2024,
            "page": 4
        }
    },
    {
        "content": """
Digital India Initiative aims to transform India into a digitally empowered society and knowledge economy.

Three Vision Areas:
1. Digital Infrastructure as a Core Utility
2. Governance and Services on Demand
3. Digital Empowerment of Citizens

Key Components:
- Broadband Highways: National Optical Fiber Network (NOFN)
- Universal Access to Mobile Connectivity
- Public Internet Access Programme
- e-Governance: Reforming Government through Technology
- e-Kranti: Electronic Delivery of Services
- Information for All: Open Data Platform
- Electronics Manufacturing: Target Net Zero Imports
- IT for Jobs: Training for IT Sector Employment
- Early Harvest Programmes: Immediate Impact Initiatives

Digital Services:
- DigiLocker: Digital document storage
- e-Hospital: Online hospital services
- e-Pathshala: Digital education platform
- Farmer Portal: Agricultural information system
- e-Sign: Digital signature service
- MyGov: Citizen engagement platform

Benefits:
- Reduced paperwork and bureaucracy
- Faster service delivery
- Transparent governance
- Digital literacy and skills development
- Job creation in IT sector
- Improved access to government services

Implementation:
- Central and state government coordination
- Public-private partnerships
- Citizen participation through MyGov platform
- Regular monitoring and evaluation
- Skill development programs for digital literacy
        """,
        "source": "Digital-India-Vision-Document.pdf",
        "metadata": {
            "scheme_type": "digital_transformation",
            "ministry": "Ministry of Electronics and Information Technology",
            "year": 2024,
            "page": 6
        }
    }
]


async def load_sample_data():
    """Load sample documents into the RAG system."""
    try:
        logger.info("🚀 Initializing RAG system...")
        rag_system = await get_rag_system()
        
        # Check system health
        is_healthy = await rag_system.health_check()
        if not is_healthy:
            logger.error("❌ RAG system is not healthy. Please check Qdrant connection.")
            return False
        
        logger.info("✅ RAG system is healthy")
        
        # Load sample documents
        logger.info(f"📄 Loading {len(SAMPLE_DOCUMENTS)} sample documents...")
        
        loaded_count = 0
        for i, doc in enumerate(SAMPLE_DOCUMENTS, 1):
            try:
                chunk_id = await rag_system.add_document(
                    content=doc["content"],
                    source=doc["source"],
                    metadata=doc["metadata"]
                )
                
                logger.info(f"✅ Loaded document {i}/{len(SAMPLE_DOCUMENTS)}: {doc['source']} (ID: {chunk_id})")
                loaded_count += 1
                
            except Exception as e:
                logger.error(f"❌ Failed to load document {i}: {e}")
        
        # Get final stats
        stats = await rag_system.get_collection_stats()
        logger.info(f"📊 Final collection stats: {stats}")
        
        # Test search functionality
        logger.info("🔍 Testing search functionality...")
        test_queries = [
            "What is PM-JAY?",
            "How to apply for Ayushman Bharat?",
            "Consumer protection rights",
            "MGNREGA employment guarantee"
        ]
        
        for query in test_queries:
            try:
                results = await rag_system.hybrid_search(query, limit=3)
                logger.info(f"🔍 Query: '{query}' → {len(results)} results")
                
                for j, result in enumerate(results[:2], 1):
                    logger.info(f"  {j}. {result.source} (score: {result.relevance_score:.3f})")
                    
            except Exception as e:
                logger.error(f"❌ Search test failed for '{query}': {e}")
        
        logger.info(f"🎉 Successfully loaded {loaded_count}/{len(SAMPLE_DOCUMENTS)} documents")
        return loaded_count == len(SAMPLE_DOCUMENTS)
        
    except Exception as e:
        logger.error(f"❌ Failed to load sample data: {e}")
        return False


async def main():
    """Main function."""
    logger.info("🚀 Starting sample data loader...")
    
    success = await load_sample_data()
    
    if success:
        logger.info("✅ Sample data loaded successfully!")
        logger.info("🎯 You can now test the RAG system with queries about government schemes")
        return 0
    else:
        logger.error("❌ Failed to load sample data")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)