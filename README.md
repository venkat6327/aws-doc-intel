# AWS Serverless AI Document Intelligence Platform

A production-grade, serverless Retrieval-Augmented Generation (RAG) SaaS platform built on AWS. Users can securely upload PDF documents, ask natural-language questions, and receive grounded answers with exact page citations.

## Architecture Overview
- **Frontend:** React, TypeScript, Vite, Tailwind CSS
- **Backend:** Python, AWS Lambda, Amazon API Gateway
- **AI & Search:** Amazon Bedrock (Titan Text Embeddings V2 & Claude), FAISS (abstracted for migration to OpenSearch Serverless / S3 Vectors)
- **Storage & Messaging:** Amazon S3, Amazon DynamoDB, Amazon SQS (+ DLQ)
- **Auth & IaC:** Amazon Cognito, AWS CDK (Python), GitHub Actions

## Repository Structure
- `frontend/` — React + TypeScript web application
- `backend/` — Python Lambda handlers, RAG pipeline, and database services
- `infrastructure/` — AWS CDK (Python) infrastructure-as-code stacks
- `docs/` — Architecture diagrams and API documentation