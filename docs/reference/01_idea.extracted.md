<!-- FROZEN REFERENCE. Auto-extracted from An_Advanced_RAG_Chatbot_for_Persian.docx. Do not edit. Cite as [ID]. -->

**An Advanced RAG Chatbot for Persian**

Let’s build an advanced RAG Chatbot that could answer any kind of Persian question correctly from Persian documents using the best and latest open-source technology stacks, techniques and tools.

For example, there is a company, organization or online shopping website that has many customers or users. The customers of an online shopping may have different questions about the products like delivery, prices, costs, shipping, etc. The users of a company may have many questions about the company’s rules, regulations or policies, or the customers of a company like ATOMA in Afghanistan may have many questions about their products, services, SIM card services, like how charge, make free call, activate internet or check their balance. 

For this kind of big companies, it is difficult to handle hundreds of customers to manages them and answer their questions with employees or call centers. Instead, there should be a chatbot that users can ask their questions about the products, services companies, etc. General Chatbots like Chat-GPT cannot answer such questions because they don’t have all the information, so here we need to build RAG Chatbot. The companies need to put just all their information that the customers need to know about their products, services, rules, regulations, FAQs or any information that they need to know in documents (DOCX, PDF or TXT) inside a directory that a RAG chatbot can process them and answer the customers questions from this documents resources without adding something or missing something. 

This Advanced RAG Chatbot must be somehow general that could work with all types of Persian texts with flexibility and adjustment. For example, if a company need a RAG Chatbot for Persian texts, so we must need to build everything from scratch for that company. Everything about the chatbot must be ready and we should just adjust or bring some little changes or adjustment based on that specific company requirement. I mean that everything must be ready beforehand like the project is ready. The project must be flexible to changes and adjustment, also for future improvements, enhancements or based on the company requirements but everything must be ready before hand. 

This is my understand and Guess about the system architecture but you can improve it or change some parts based on your proven advanced recent technology, tools, techniques or architecture. 

**Advanced RAG Persian Chatbot**

**A: Knowledge base Preparing**

**Step 1: Documents:**

- Documents must be checked by humans that must be healthy with clear Persian headings, subheadings, texts, tables and should not be corrupted

- Document formats (DOCX, PDF, TXT)

- All these documents put inside a directory with sub-directories based on their types. 

- Documents

- DOCX

- PDF

- TXT

**Step 2: Document Extraction:**

- Extract everything from the documents like headings, subheadings, texts, tables and any information and nothing should be left.

- Make sure that everything is extracted and nothing is left of corrupted while extracting, and use proper tools for extracting 

**Step 3: Processing:**

- Clean the extracted Persian texts

- Make sure that the cleaning is done properly with proper tools that should not remove or corrupt any information and make ready a clean text of information

**Step 4: ****Chunking:**

- Chunk the cleaned texts into proper chunks with proper strategy 

- With good clear and structure data chunking and metadata preserving 

**Step 5:  ****Embedding the chunks:**

- Embed or index the chunks with a powerful open-source embedding models that is the best for Persian Texts

**Step 6: Save the ****embedded chunks:**

- Choose the correct and right database to save the embedded chunks

- This is or knowledge base or source of information that the chatbot should answer from.

**A: ****Querying from ****Knowledge base**

**Step 1: ****Preprocessing the ****query**

- Clean the query using the same function used for knowledge base text cleaning

**Step 2: Understand the que****ry**** **

- If there is a single question in the query, so as pass it as single question

- If there are many questions in the query, so separate the questions and pass each question separately but still it is considered one single query. I think it is better to find each question’s answer from knowledge base easily

**Step 3: Embed each question**

- Embed or index each question separately

- If the on query contain many questions, so embed or index each question separately, but still considered as single query and passed it as single query.

- Use the same embedding model used for knowledgebase text embedding

- With this embedding model we could search the similar text from knowledge base based on semantic similarity

- You can add key-word match similarity and combine it with semantic similarity to find more correct and relevant data or information

**Step 4:  ****Searching the knowledge **

- Find the top related to texts to the query to answer the question

- Pass the related texts to an LLM to generate the final correct answer

This is how the system work and the architecture look as I think. It is what I remember from my RAG studies, maybe I am not right or miss something, but you can check, investigate or do a deep research and think and then rectify if I were wrong, or add the missing parts to improve the architecture. 

**Notes: **

- Try to use the most advanced proven open-source technology and tools tacks

- Use the best models like embedding models and LLM models that has the best proven performance for Persian texts.

- This Chatbot is for Afghanistan, so there is a little difference in Persian words, but not too much. Afghanistan language is also Persian but a different name Dari with very little change in accents and some words, consider this too if possible, if not the Persian is also ok.

After the chatbot is built. so the users and customers can ask and answer any kind Persian question from those documents and the company, organization or online shopping just put all the information in documents files and put them in that specific directory based on their category (DOCX, PDF, TXT).

  Consider this challenge this that the admin may delete a document, add a new document or edit a document.

Note: We have already made a simple RAG Chatbot for Zeb-Hazaragi Website that is working fine and perfectly now, so you can see that too and get some ideas too but that one is a small RAG chatbot, so the new one we make is more professional and advanced. 

After building this advanced RAG Chatbot, can I use of sell this Persian RAG Chatbot for any company or organization to use it just by putting their own documents as a real production that their users can use it actually and handling hundreds of users. Or even integrate into an online shopping that can put their own documents about their products and their customers can use it?
