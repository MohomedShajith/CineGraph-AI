import ast
import joblib
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from utils import extract_names


movies = pd.read_csv('data/tmdb_5000_movies.csv')
credits = pd.read_csv('data/tmdb_5000_credits.csv')

#print(movies.columns.tolist())
#print(credits.columns.tolist())
#print(movies.shape)
#print(credits.shape)

data = pd.merge(movies, credits, left_on='id', right_on='movie_id')
#print(data.shape)
#print(data.columns.tolist())

drop_cols = ['budget', 'homepage', 'original_language', 'original_title', 'production_companies', 'production_countries', 'release_date', 'revenue', 'runtime', 'spoken_languages', 'status', 'tagline', 'vote_count', 'movie_id', 'title_y']
data = data.drop(columns=drop_cols)
data = data.rename(columns={'title_x': 'title'})

#print(data.head())
#print(data.isnull().sum())

data = data.dropna(subset=['overview'])
#print(data.isnull().sum())

   


data['genres'] = data['genres'].apply(extract_names)
data['keywords'] = data['keywords'].apply(extract_names)
data['cast'] = data['cast'].apply(extract_names)
data['crew'] = data['crew'].apply(lambda x: extract_names(x, job='Director'))
data['overview'] = data['overview'].apply(lambda x: x.split())

data['cast'] = data['cast'].apply(lambda x: x[:3])
data['tags'] = data['cast']+data['crew']+data['genres']+data['keywords']+data['overview']
data['tags'] = data['tags'].apply(lambda x: " ".join(x))

#print(data['tags'].head())

data = data[['id', 'title', 'tags']]
data = data.reset_index(drop=True)

#print(data.head())
#print(data.shape)

vectorizer = TfidfVectorizer(stop_words='english')
tfidf_matrix = vectorizer.fit_transform(data['tags'])
#print(tfidf_matrix.shape)
cosine = cosine_similarity(tfidf_matrix)
print(cosine.shape)

joblib.dump(cosine,"model/cosine_similarity.pkl")
joblib.dump(data,"model/embedded_data.pkl")

