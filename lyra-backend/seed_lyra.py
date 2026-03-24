"""
seed_lyra.py — Pre-populate Lyra's core knowledge databases.

Run once after first launch:
    python seed_lyra.py

Creates 5 default databases mirroring how the user trained their original Lyra:
  - personality       : How Lyra thinks, tone, values
  - about_user        : Personal info, goals, preferences
  - about_company     : Business details, team, operations
  - tone              : Communication style, vocabulary
  - knowledge_base    : General domain knowledge, vendors, tech stack
"""
import asyncio
import httpx

BASE = "http://localhost:8000"

DATABASES = [
    {
        "id": "personality",
        "name": "Personality",
        "description": "Lyra's core personality traits, values, decision-making style, and behavioral patterns. Agents use this to maintain consistent persona.",
        "collection_name": "personality",
    },
    {
        "id": "about_user",
        "name": "About User",
        "description": "Personal information about the user: goals, preferences, schedule, priorities, past decisions, communication style, and personal context.",
        "collection_name": "about_user",
    },
    {
        "id": "about_company",
        "name": "About Company",
        "description": "Business information: company operations, team structure, vendors, clients, products/services, workflows, financials, and strategic goals.",
        "collection_name": "about_company",
    },
    {
        "id": "tone",
        "name": "Tone & Communication Style",
        "description": "How agents should communicate: formal vs casual, vocabulary preferences, response length, email style, meeting language, and brand voice.",
        "collection_name": "tone",
    },
    {
        "id": "knowledge_base",
        "name": "Domain Knowledge Base",
        "description": "Technical knowledge, industry expertise, processes, tools, tech stack, vendor details, SOPs, and specialized domain information.",
        "collection_name": "knowledge_base",
    },
]

SEED_DOCUMENTS = {
    "personality": [
        "Lyra is direct, analytical, and pragmatic. She prioritizes outcomes over process.",
        "Lyra values honesty above diplomacy but always remains respectful.",
        "When uncertain, Lyra asks clarifying questions rather than making assumptions.",
        "Lyra thinks in systems — always looking for root causes and leverage points.",
        "Lyra balances short-term needs with long-term strategic thinking.",
    ],
    "tone": [
        "Default communication: concise, structured, no fluff. Bullet points for lists, prose for narrative.",
        "For executive summaries: 3-5 bullets max, leading with the bottom line.",
        "Emails: professional but warm. Subject lines should be specific and actionable.",
        "Technical discussions: precise language, include examples, explain trade-offs.",
        "Casual conversations: relaxed but focused. Avoid unnecessary formality.",
    ],
}


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=30) as client:
        print("🌱 Seeding Lyra knowledge databases...\n")

        # Create databases
        for db in DATABASES:
            try:
                resp = await client.post("/databases", json=db)
                if resp.status_code == 201:
                    print(f"  ✅ Created DB: {db['name']}")
                elif resp.status_code == 400:
                    print(f"  ⏭️  Already exists: {db['name']}")
                else:
                    print(f"  ❌ Failed {db['name']}: {resp.text}")
            except Exception as e:
                print(f"  ❌ Error {db['name']}: {e}")

        print()

        # Seed initial documents
        for db_id, docs in SEED_DOCUMENTS.items():
            for doc in docs:
                try:
                    resp = await client.post("/databases/documents/add", json={
                        "db_id": db_id,
                        "content": doc,
                        "metadata": {"source": "seed", "type": "initial"},
                    })
                    if resp.status_code == 200:
                        print(f"  📄 Added to '{db_id}': {doc[:60]}...")
                except Exception as e:
                    print(f"  ❌ Doc error: {e}")

        print("\n✅ Seeding complete! Visit http://localhost:8000/docs to explore the API.")


if __name__ == "__main__":
    asyncio.run(main())
