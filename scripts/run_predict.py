from app.models.trainer import TrainerService
from app.data.loader import DataLoader
from app.utils.movielens_titles import load_movie_titles

def run():
    print("\n=== LOADING MODEL ===")
    trainer = TrainerService()
    trainer.load("../model/lightfm_model.pkl")

    # Load dataset (for item features)
    dl = DataLoader(mode="movielens")
    data = dl.load_initial()
    item_features = data.get("item_features")

    # Load movie titles
    titles = load_movie_titles()

    # Test recommend for user 0
    user_id = 82
    top_n = 5

    recs = trainer.recommend(
        user_id=user_id,
        top_n=top_n,
        item_features=item_features
    )

    print("\n=== RECOMMENDATION RESULT ===")
    print(f"User {user_id} → Top {top_n} movies:\n")

    for item_id in recs:
        title = titles.get(item_id, "Unknown Title")
        print(f"- [{item_id}] {title}")

if __name__ == "__main__":
    run()
