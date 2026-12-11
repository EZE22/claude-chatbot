# Plan

## Done

- [x] Step 1: Create the learning-sandbox workspace in the Claude Console
- [x] Step 2: Buy prepaid credits with auto-reload off, so spending has a hard cap
- [x] Step 3: Create a named API key in the learning-sandbox workspace
- [x] Step 4: Set up the project folder with .env, .gitignore, and .cursorignore
- [x] Step 5: Create a virtual environment and install anthropic and python-dotenv
- [x] Step 6: Build the chat loop with conversation history
- [x] Step 7: Add a system prompt with a role and a scope rule
- [x] Step 8: Handle API errors by type and roll back history on failure
- [x] Step 9: Track tokens and cost per turn and per session
- [x] Step 10: Stream replies as Claude writes them

## Next

- [ ] Add __pycache__ to .gitignore
- [ ] Add requirements.txt so anyone can rebuild the environment
- [ ] Add .env.example showing the variable name with no real key
- [ ] Initialize Git, confirm .env is not tracked, and push to GitHub
- [ ] Move model name and prices into settings so switching models is one change

## Later

- [ ] Trim or summarize long history to control input token cost
- [ ] Use this as the Claude provider in the multi provider AI key tester
