##Task 2 is to work hands on the github

Git and Visual Studio Code are used to manage project files and perform version control operations.
## First to install git from website and also Create a account at the github 
## To check if the git is installed go to terminal and type 
-Git --version

### set  Git Username and Email

git config --global user.name "Your Name"
git config --global user.email "Your GitHub Email"

These commands configure the author information associated with Git commits.

### Verify Configuration

git config user.name
git config user.email

## 5. Practical Exercise 2 – Repository Creation 
Go  to the github and create a new reository 
A practice repository named `Practice` was created for learning Git and GitHub operations independently of the assigned capstone repository.

### Repository Files

- README.md
- .gitignore

### README.md

The README file contains the repository name, purpose, learning activities and project information.

### .gitignore

The .gitignore file specifies files and folders that Git should not track.

Examples:

```gitignore
__pycache__/
*.pyc
.env
.venv/
```

This helps prevent generated files and sensitive configuration information from being committed.

## 6. Practical Exercise 3 – Repository Cloning

Cloning creates a local copy of a remote GitHub repository.

### Assigned Repository
If we have already a repo a team member has created and we need to work on that repo then we need to clone the repo 
git clone https://github.com/bootcamp-hackerearth/Batch-Nov-2026-09.git


### Navigate to the Repository


cd Batch-Nov-2026-09


###  To Open in Visual Studio Code


code .


The assigned repository is available locally for development and submission.

## 7. Practical Exercise 4 – Branch Creation

A branch allows developers to work independently without modifying another developer's branch.

### Create Individual Submission Branch
To create a  individual

git switch -c Batch-Nov-2026-09_Bhuvaneshwari_V

### Verify Current Branch

```powershell
git branch --show-current
```
### Push Individual Branch

```powershell
git push -u origin Batch-Nov-2026-09_Bhuvaneshwari_V
```

### Result

The individual submission branch was successfully created locally and pushed to GitHub.

## 8. Practical Exercise 5 – Staging, Committing and Pushing

### Check Repository Status


git status


Displays modified, staged and untracked files.

### Stage a File


git add README.md


Adds selected changes to the staging area.

### Commit Changes


git commit -m "Add Git and GitHub practice documentation"


Records staged changes in the local Git repository.

### Push Changes


git push

Uploads local commits to the configured remote branch.

### View Commit History

git log --oneline


Displays a summary of previous commits.

## 9. Practical Exercise 6 – Feature Branch

A temporary feature branch is used to develop and review changes independently before merging them.

### Create a Feature Branch

Inside the personal practice repository:



### Modify a File

Update README.md with the Git and GitHub learning objectives and practical activities.

### Stage and Commit Changes

```powershell
git add README.md
git commit -m "Add Git and GitHub practice documentation"
```

### Push Feature Branch

```powershell
git push -u origin feature/repo-setup
```

This makes the feature branch available on GitHub.

## 10. Practical Exercise 7 – Pull Request

A pull request allows developers to propose changes and review them before merging.



### Pull Request Details

- Base branch: main
- Compare branch: feature/repo-setup
- Title: Add Git and GitHub practice documentation

### Purpose

Pull requests improve code quality, support collaboration and provide a record of proposed changes.

## 11. Practical Exercise 8 – Merging a Pull Request

Merging combines changes from one branch into another.

### Procedure

1. Open the pull request in the practice repository.
2. Review the changed files.
3. Select Merge pull request.
4. Select Confirm merge.
5. Verify the updated README.md in the main branch.

The merge exercise must be performed only in the personal practice repository, not in another trainee's branch.

## 12. Practical Exercise 9 – Delete the Temporary Feature Branch

After a successful merge, the temporary feature branch can be deleted.

### Delete Remote Feature Branch

Use the Delete branch option on the merged GitHub pull request.

### Update Local Main Branch


git switch main
git pull origin main

## to get the folders name 
Get-ChildItem
# To create the new file through command prompt
New-Item name Item-Type