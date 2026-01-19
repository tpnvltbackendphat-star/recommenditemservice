import os

def load_movie_titles():

    current_dir = os.path.dirname(os.path.abspath(__file__))  # app/utils
    path = os.path.join(current_dir, "../datatest/ml-100k/ml-100k/u.item")
    path = os.path.normpath(path)# normalize slashes

    if not os.path.exists(path):
        raise FileNotFoundError(f"Cannot find MovieLens file: {path}")

    titles = {}
    with open(path, encoding="latin-1") as f:
        for line in f:
            parts = line.strip().split("|")
            movie_id = int(parts[0])
            title = parts[1]
            titles[movie_id - 1] = title
    return titles
