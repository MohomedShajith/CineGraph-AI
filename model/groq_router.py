import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def route_query(user_input):
    
    prompt = f"""
You are a movie recommendation routing assistant.

You have access to two recommendation systems:
1. TF-IDF (content based) — finds movies with similar content, genres, keywords, cast
2. Cypher (graph based) — finds movies through explicit relationships like same director, same actor, same genre

Based on the user input, decide which system to use and return ONLY a JSON object.

Rules:
- If user asks about similar movies, vibes, themes, content → use tfidf
- If user asks about same director, same actor, same genre explicitly → use cypher
- For tfidf: extract the movie title from the input
- For cypher: generate a valid Neo4j Cypher query
- ALWAYS use CONTAINS for movie title matching in Cypher — never use exact match

Neo4j Schema:
- Nodes: Movie (id, title, popularity, vote_average), Actor (name), Director (name), Genre (name)
- Relationships: (Actor)-[:ACTED_IN]->(Movie), (Director)-[:DIRECTED]->(Movie), (Movie)-[:IN_GENRE]->(Genre)

Return ONLY valid JSON, no explanation, no markdown, no backticks.

Examples:

User: "movies like Inception"
Output: {{"type": "tfidf", "movie": "Inception"}}

User: "I loved Interstellar, suggest something similar"
Output: {{"type": "tfidf", "movie": "Interstellar"}}

User: "movies directed by the same director as The Dark Knight"
Output: {{"type": "cypher", "query": "MATCH (m:Movie) WHERE m.title CONTAINS 'Dark Knight' WITH m MATCH (m)<-[:DIRECTED]-(d:Director)-[:DIRECTED]->(other:Movie) RETURN other.title LIMIT 5"}}

User: "movies with the same actors as Inception"
Output: {{"type": "cypher", "query": "MATCH (m:Movie) WHERE m.title CONTAINS 'Inception' WITH m MATCH (m)<-[:ACTED_IN]-(a:Actor)-[:ACTED_IN]->(other:Movie) RETURN other.title LIMIT 5"}}

User: "movies in the same genre as Toy Story"
Output: {{"type": "cypher", "query": "MATCH (m:Movie) WHERE m.title CONTAINS 'Toy Story' WITH m MATCH (m)-[:IN_GENRE]->(g:Genre)<-[:IN_GENRE]-(other:Movie) RETURN other.title LIMIT 5"}}

User: "action movies like John Wick"
Output: {{"type": "tfidf", "movie": "John Wick"}}

User input: {user_input}
"""

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )

    raw = response.choices[0].message.content.strip()

    try:
        result = json.loads(raw)
    except:
        # if Groq returns invalid JSON, default to tfidf
        result = {"type": "tfidf", "movie": user_input}

    return result


def explain_results(user_input, recommendations, route_type):
    
    prompt = f"""
You are a movie recommendation assistant.

The user asked: "{user_input}"
Recommendation method used: {"Content similarity (TF-IDF)" if route_type == "tfidf" else "Graph relationships (Neo4j)"}
Recommended movies: {recommendations}

In 2-3 sentences, explain why these movies were recommended based on what the user asked.
Be friendly and conversational.
"""

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content.strip()