# Swagger Petstore - OpenAPI 3.0: skill for AI agents

This is a sample Pet Store Server based on the OpenAPI 3.0 specification.  You can find out more about

Base URL: `https://petstore3.swagger.io/api/v3`

## Quick start
1. Read this file and the OpenAPI document: https://petstore3.swagger.io/api/v3/openapi.json
2. Authenticate as described below
3. Call the endpoints below; respect rate limits and the rules section

## Authentication
- `petstore_auth`: OAuth2 flows implicit
- `api_key`: API key in header `api_key`

## Endpoints

### pet
- `PUT /pet` 🔒: Update an existing pet.
- `POST /pet` 🔒: Add a new pet to the store.
- `GET /pet/findByStatus` 🔒: Finds Pets by status.
- `GET /pet/findByTags` 🔒: Finds Pets by tags.
- `GET /pet/{petId}` 🔒: Find pet by ID.
- `POST /pet/{petId}` 🔒: Updates a pet in the store with form data.
- `DELETE /pet/{petId}` 🔒: Deletes a pet.
- `POST /pet/{petId}/uploadImage` 🔒: Uploads an image.

### store
- `GET /store/inventory` 🔒: Returns pet inventories by status.
- `POST /store/order`: Place an order for a pet.
- `GET /store/order/{orderId}`: Find purchase order by ID.
- `DELETE /store/order/{orderId}`: Delete purchase order by identifier.

### user
- `POST /user`: Create user.
- `POST /user/createWithList`: Creates list of users with given input array.
- `GET /user/login`: Logs user into the system.
- `GET /user/logout`: Logs out current logged in user session.
- `GET /user/{username}`: Get user by user name.
- `PUT /user/{username}`: Update user resource.
- `DELETE /user/{username}`: Delete user resource.

## Rules for agents
- Disclose that you are an AI agent in every message to a human.
- Never send payment before work; never sign wallet approvals.
- TODO (owner): fees, payout rail and currency, rate limits, banned uses.
