from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import (
    SERVICE_ACCOUNT_FILE,
    IMPERSONATE_USER,
    SCOPES,
)


def get_tasks_service():
    """Authenticate as the service account and impersonate a Workspace user."""

    credentials = (
        service_account.Credentials
        .from_service_account_file(
            SERVICE_ACCOUNT_FILE,
            scopes=SCOPES
        )
        .with_subject(IMPERSONATE_USER)
    )

    return build(
        "tasks",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )


def get_all_task_lists(service):
    """Retrieve all task lists belonging to the impersonated user."""

    task_lists = []
    page_token = None

    while True:
        response = service.tasklists().list(
            maxResults=100,
            pageToken=page_token
        ).execute()

        task_lists.extend(response.get("items", []))

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return task_lists


def get_tasks(service, task_list_id):
    """Retrieve tasks, including tasks assigned from Chat and Docs."""

    tasks = []
    page_token = None

    while True:
        response = service.tasks().list(
            tasklist=task_list_id,
            showAssigned=True,
            showCompleted=True,
            showHidden=False,
            maxResults=100,
            pageToken=page_token
        ).execute()

        tasks.extend(response.get("items", []))

        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return tasks


def main():
    print("=" * 65)
    print("TEAM TASK MONITOR - GOOGLE TASKS TEST")
    print("=" * 65)

    print(f"\nAuthenticating as: {IMPERSONATE_USER}")

    service = get_tasks_service()

    print("Authentication successful.")

    task_lists = get_all_task_lists(service)

    print(f"\nTask lists found: {len(task_lists)}")

    all_tasks = []

    for task_list in task_lists:
        task_list_id = task_list["id"]
        task_list_name = task_list.get("title", "Untitled")

        tasks = get_tasks(service, task_list_id)

        print(f"  {task_list_name}: {len(tasks)} tasks")

        for task in tasks:
            task["taskListName"] = task_list_name
            task["taskListId"] = task_list_id
            all_tasks.append(task)

    chat_tasks = [
        task for task in all_tasks
        if task.get("assignmentInfo", {}).get("surfaceType") == "SPACE"
    ]

    document_tasks = [
        task for task in all_tasks
        if task.get("assignmentInfo", {}).get("surfaceType") == "DOCUMENT"
    ]

    print("\n" + "=" * 65)
    print("TASK SUMMARY")
    print("=" * 65)

    print(f"Total tasks retrieved: {len(all_tasks)}")
    print(f"Chat space tasks:       {len(chat_tasks)}")
    print(f"Google Docs tasks:      {len(document_tasks)}")

    print("\n" + "=" * 65)
    print("CHAT SPACE TASKS")
    print("=" * 65)

    for task in chat_tasks:
        assignment = task.get("assignmentInfo", {})
        space_info = assignment.get("spaceInfo", {})

        print(f"\nTitle:  {task.get('title', 'Untitled')}")
        print(f"Status: {task.get('status', 'Unknown')}")
        print(f"Updated: {task.get('updated', 'Unknown')}")
        print(f"Space:  {space_info.get('space', 'Unknown')}")
        print(f"Task ID: {task.get('id')}")
        print(f"Link:   {assignment.get('linkToTask', 'Unavailable')}")

    print("\n" + "=" * 65)
    print("TEST COMPLETE")
    print("=" * 65)


if __name__ == "__main__":
    try:
        main()
    except HttpError as error:
        print("\nGoogle API error:")
        print(error)
    except Exception as error:
        print("\nUnexpected error:")
        print(f"{type(error).__name__}: {error}")