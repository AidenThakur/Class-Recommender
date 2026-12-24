"""Group majors by the cosine similarity of their course descriptions."""
import csv
import pickle
from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from scipy.spatial.distance import squareform
from sklearn.metrics.pairwise import cosine_similarity

from common import OUTPUT_DIR, build_profiles, load_majors

LINKAGE_METHOD = "average"  # suits cosine distance (Ward assumes Euclidean)
MAX_CLUSTER_SIZE = 10
OUTPUT_DIR.mkdir(exist_ok=True)
OUTPUT_SIMILARITY_CSV = OUTPUT_DIR / "major_similarity_matrix.csv"
OUTPUT_DENDROGRAM_PNG = OUTPUT_DIR / "major_clusters_dendrogram.png"
OUTPUT_CLUSTERS_CSV = OUTPUT_DIR / "major_cluster_assignments.csv"
LINKAGE_FILE = OUTPUT_DIR / "major_linkage.pkl"
OPTIMAL_THRESHOLD_FILE = OUTPUT_DIR / "optimal_threshold.txt"

# --- Main Execution ---
if __name__ == "__main__":
    major_names, texts = load_majors()
    _, profiles = build_profiles(texts)
    similarity_matrix = pd.DataFrame(
        cosine_similarity(profiles), index=major_names, columns=major_names)
    similarity_matrix.to_csv(OUTPUT_SIMILARITY_CSV)

    distance_matrix = np.clip(1 - similarity_matrix.values, 0, None)
    np.fill_diagonal(distance_matrix, 0)
    linked = linkage(squareform(distance_matrix, checks=False), method=LINKAGE_METHOD)
    with open(LINKAGE_FILE, "wb") as f:
        pickle.dump(linked, f)

    # 4.5 Find Optimal Distance Threshold for Clustering Line
    print(f"\nFinding optimal distance threshold for max cluster size <= {MAX_CLUSTER_SIZE}...")
    optimal_threshold = 0.0
    last_valid_threshold = 0.0
    found_threshold = False
    merge_distances = sorted(np.unique(linked[:, 2]))
    for i, d in enumerate(merge_distances):
        labels = fcluster(linked, t=d, criterion='distance')
        counts = Counter(labels)
        max_size_at_this_level = max(counts.values()) if counts else 0
        if max_size_at_this_level > MAX_CLUSTER_SIZE:
            optimal_threshold = last_valid_threshold
            found_threshold = True
            print(f"  Threshold {d:.4f} resulted in max cluster size {max_size_at_this_level} (> {MAX_CLUSTER_SIZE}).")
            print(f"  Using previous threshold: {optimal_threshold:.4f}")
            break
        else:
            last_valid_threshold = d
    if not found_threshold:
        optimal_threshold = last_valid_threshold
        print(f"  All merge distances resulted in clusters <= {MAX_CLUSTER_SIZE}.")
        print(f"  Using highest valid threshold: {optimal_threshold:.4f}")

    # Determine the final cluster labels at the optimal threshold
    final_labels = fcluster(linked, t=optimal_threshold, criterion='distance')
    num_clusters = len(set(final_labels))
    print(f"Optimal threshold {optimal_threshold:.4f} results in {num_clusters} clusters.")
    # Save the optimal threshold
    try:
        with open(OPTIMAL_THRESHOLD_FILE, 'w') as f:
            f.write(str(optimal_threshold))
        print(f"Optimal threshold saved to: {OPTIMAL_THRESHOLD_FILE}")
    except Exception as e:
        print(f"Error saving optimal threshold: {e}")

    # 5. Generate and Plot Dendrogram
    print(f"\nGenerating dendrogram plot...")
    # Increase the height (second value) significantly for better label spacing
    plt.figure(figsize=(15, 25)) # Adjusted from (15, 8) - Try tuning this height if needed

    try:
        dendrogram(
            linked,
            labels=major_names,
            orientation='right', # Makes labels easier to read for many items
            leaf_rotation=0,  # Rotation for horizontal labels
            leaf_font_size=10, # Adjust font size if needed, but size is main factor
            distance_sort='descending', # Sort branches by distance
            show_leaf_counts=False # Don't show counts in parentheses for leaves
        )

        plt.title(f'Hierarchical Clustering Dendrogram of Majors (Method: {LINKAGE_METHOD})')
        plt.xlabel(f'Distance (1 - cosine similarity)')
        plt.ylabel('Major Program')
        plt.tight_layout() # Adjust layout to prevent labels overlapping
        # Add some padding specifically to the left to ensure labels aren't cut off
        plt.subplots_adjust(left=0.3) # Increase left margin (adjust value 0.1 to 0.4 as needed)

        if found_threshold or optimal_threshold > 0:
             plt.axvline(x=optimal_threshold, color='r', linestyle='--',
                         label=f'Cluster Threshold ({num_clusters} clusters, max size <= {MAX_CLUSTER_SIZE})')
             plt.legend(loc='upper left')

        # Save the plot
        plt.savefig(OUTPUT_DENDROGRAM_PNG, dpi=300) # Save with high resolution
        print(f"Dendrogram saved to: {OUTPUT_DENDROGRAM_PNG}")

        # Optional: Show the plot interactively
        # plt.show()

    except Exception as e:
        print(f"Error generating or saving dendrogram: {e}")

    # 6. Save Cluster Assignments to CSV
    print(f"\nSaving cluster assignments to: {OUTPUT_CLUSTERS_CSV}")
    try:
        # Create a list of dictionaries for easy writing with DictWriter
        cluster_data = []
        for major, cluster_id in zip(major_names, final_labels):
            cluster_data.append({'Major Name': major, 'Cluster ID': cluster_id})

        # Sort by Cluster ID then Major Name for readability (optional)
        cluster_data.sort(key=lambda x: (x['Cluster ID'], x['Major Name']))

        with open(OUTPUT_CLUSTERS_CSV, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['Major Name', 'Cluster ID']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            writer.writerows(cluster_data)
        print("Cluster assignments saved successfully.")

    except IOError as e:
        print(f"Error writing cluster assignments CSV: {e}")
    except Exception as e:
        print(f"An unexpected error occurred saving cluster assignments: {e}")

    print("\n--- Processing Complete ---") 