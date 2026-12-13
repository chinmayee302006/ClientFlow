## Application Screenshots

### 1. Login Page
<img width="958" height="471" alt="Screenshot 2026-12-13 195054" src="https://github.com/user-attachments/assets/03868391-8ada-4019-9e61-b2ac58f3b291" />

### 2. Registration Page
<img width="948" height="474" alt="Screenshot 2026-12-13 195108" src="https://github.com/user-attachments/assets/d729303a-f8f8-45d9-8c7c-4e9459456567" />

### 3. Dashboard
<img width="957" height="473" alt="Screenshot 2026-12-13 195136" src="https://github.com/user-attachments/assets/a0ca0d9d-675a-4d67-97ae-e70c92a4f5d0" />

### 4. Client Management
<img width="959" height="472" alt="Screenshot 2026-12-13 195151" src="https://github.com/user-attachments/assets/8bc42adb-2fd8-4796-a3fd-00db84323b3b" />

### 5. Project Management
<img width="959" height="471" alt="Screenshot 2026-12-13 195225" src="https://github.com/user-attachments/assets/3e8a9a17-bea3-4eeb-a46e-88ae766b180c" />

### 6. Task Management
<img width="958" height="473" alt="Screenshot 2026-12-13 195233" src="https://github.com/user-attachments/assets/d89aa19e-d02c-4e6c-a187-b5be16d18db8" />


## System Architecture

ClientFlow follows a three-layer architecture:

1. **Frontend:** React.js and Vite provide the user interface for managing clients, projects, and tasks.
2. **Backend:** FastAPI handles REST API requests, authentication, business logic, and MCP requests.
3. **Database:** MongoDB Atlas stores user accounts, clients, projects, and tasks.

### MCP Integration

ClientFlow integrates an MCP server using the official Python MCP SDK and Streamable HTTP transport.

External AI clients such as Claude can connect to the MCP endpoint using authenticated Bearer tokens and interact with workspace data through 16 MCP tools.

### Application Flow

React Frontend → FastAPI Backend → MongoDB Atlas

External MCP Client → MCP Server → Shared Business Logic → MongoDB Atlas
