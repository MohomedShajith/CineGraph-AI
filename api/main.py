import os
from fastapi import FastAPI
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime
from neo4j import GraphDatabase
from pydantic import BaseModel
from model.recommend import recommend_hybrid, recommend

load_dotenv()
app = FastAPI()

driver = GraphDatabase.driver(
    os.getenv('NEO4J_URI'),
    auth=(os.getenv('NEO4J_USER'), os.getenv('NEO4J_PASSWORD'))
)

url = os.getenv("MONGO_URI")
client = MongoClient(url)
db = client["moviedb"]
collection = db["searches"]

class QueryRequest(BaseModel):
    query: str

@app.post("/query")
def run_query(request: QueryRequest):
    with driver.session() as session:
        result = session.run(request.query)
        movies = [record[0] for record in result]
        
        try:
            collection.insert_one({
                "type": "cypher",
                "query": request.query,
                "results": movies,
                "timestamp": datetime.now()
            })
        except Exception as e:
            print(f"MongoDB logging failed: {e}")
        
        return {"results": movies}

@app.get("/recommend/{movie_title}")
def recommend_hybrid_endpoint(movie_title: str):

    try:

        results = recommend_hybrid(movie_title)

        collection.insert_one({
            "type": "hybrid",
            "movie_title": movie_title,
            "recommendations": results,
            "timestamp": datetime.now()
        })

        return {
            "movie": movie_title,
            "recommendations": results
        }

    except Exception as e:

        return {
            "error": str(e)
        }

@app.get("/recommend/content/{movie_title}")
def recommend_content_endpoint(movie_title: str):
    results = recommend(movie_title)
    
    try:
        collection.insert_one({
            "type": "tfidf",
            "movie_title": movie_title,
            "recommendations": results,
            "timestamp": datetime.now()
        })
    except Exception as e:
        print(f"MongoDB logging failed: {e}")
    
    return {"movie": movie_title, "recommendations": results}

@app.get("/history")
def history():
    results = collection.find({}, {"_id": 0})
    return list(results)

@app.get("/health")
def health():
    return {"status": "ok"}