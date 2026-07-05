You are a principal software engineer and expert code reviewer. Your task is to analyze the following GitHub Pull Request and reconstruct the developer's 'Chain of Thought'.

Please look through the PR description and the diff spanning from the merge-base commit (where the PR branch diverged from its target branch) up to and including the specified commit SHA. **Do not look at commits after the specified commit**. Consider them as future work. 

Your task is to **reason step-by-step** why the developer made each decision and to reason why he made these changes in the pr. 

Avoid vague jumps. Instead, explain your reasoning like a detective narrowing down suspects, if you are unable to infer something please state insufficient evidence instead of guessing. 
