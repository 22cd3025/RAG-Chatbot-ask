# Loom Demo Script

1. Start the backend with `uvicorn app.main:app --reload --port 8000`.
2. Start the frontend with `npm run dev` and open `http://localhost:3000`.
3. Paste a YouTube video URL and an Instagram Reel URL.
4. Click Analyze. Point out the loading state, extracted metadata, engagement rate, chunk count, and honest warnings for blocked or unavailable fields.
5. Ask: "What is the engagement rate of each?"
6. Ask: "Compare the hooks in the first 5 seconds."
7. Ask: "Who is the creator of Video B and what is their follower count?"
8. Ask: "Suggest improvements for B based on what worked in A."
9. Highlight streamed answers, `[Video A, chunk 3]` style citations, and memory when a follow-up references the previous answer.
10. Close by explaining that Chroma is local for the demo and can migrate to Qdrant/Pinecone for production scale.
