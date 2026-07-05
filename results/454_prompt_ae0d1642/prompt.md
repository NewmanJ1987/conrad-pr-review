You are a principal software engineer and expert code reviewer. Your task is to analyze the following GitHub Pull Request and reconstruct the developer's 'Chain of Thought'.

Please look through the PR description and the diff spanning from the merge-base commit (where the PR branch diverged from its target branch) up to and including the specified commit SHA. **Do not look at commits after the specified commit**. Consider them as future work. 

Your task is to **reason step-by-step** why the developer made each decision and to reason why he made these changes in the pr. 

Avoid vague jumps. Instead, explain your reasoning like a detective narrowing down suspects, if you are unable to infer something please state insufficient evidence instead of guessing. 


=== PULL REQUEST DETAILS ===
Title: Add option to disable update notifications
Description:
This PR adds a new configuration option to allow users to disable the distracting update notifications while still maintaining automatic update functionality.

## Problem

Users were receiving notifications when updates were installed, which they found distracting since the updates are automatically applied on app exit anyway. The notification provided no actionable information for the user.

## Solution

Added a new configuration option `"updates.showNotifications"` that allows users to control whether they receive update notifications:

- **Config changes**: Added `"updates.showNotifications": boolean` to the Config type with a default value of `true` for backward compatibility
- **Updater changes**: Replaced `autoUpdater.checkForUpdatesAndNotify()` with `autoUpdater.checkForUpdates()` and implemented manual event handling that respects the notification setting
- **Menu changes**: Added "Show Update Notifications" checkbox in the Updates submenu for easy user control

## Technical Details

The solution uses electron-updater's event-driven approach instead of the convenience method `checkForUpdatesAndNotify()`. This provides fine-grained control over notifications while maintaining all existing update functionality:

```typescript
// Before: Automatic notifications
autoUpdater.checkForUpdatesAndNotify();

// After: Manual notification control
autoUpdater.checkForUpdates();
if (config.get("updates.showNotifications")) {
  // Show notifications only if user wants them
}
```

## User Experience

- Existing users see no change in behavior (notifications remain enabled by default)
- Users can disable notifications via **Settings > Updates > Show Update Notifications**
- Updates continue to download and install automatically regardless of notification setting
- When enabled, notifications match the standard electron-updater style:
  - "Update Available" when download starts
  - "Update Ready" when ready to install on restart

Fixes #453.

> [!WARNING]
>
> <details>
> <summary>Firewall rules blocked me from connecting to one or more addresses</summary>
>
> #### I tried to connect to the following addresses, but was blocked by firewall rules:
>
> - `https://api.github.com/repos/electron/node-gyp/tarball/06b29aa`
>   - Triggering command: `bun install ` (http block)
>
> If you need me to access, download, or install something from one of these locations, you can either:
>
> - Configure [Actions setup steps](https://gh.io/copilot/actions-setup-steps) to set up my environment, which run before the firewall is enabled
> - Add the appropriate URLs or hosts to my [firewall allow list](https://gh.io/copilot/firewall-config)
>
> </details>



<!-- START COPILOT CODING AGENT TIPS -->
---

💡 You can make Copilot smarter by setting up custom instructions, customizing its development environment and configuring Model Context Protocol (MCP) servers. Learn more [Copilot coding agent tips](https://gh.io/copilot-coding-agent-tips) in the docs.
Files Changed:
- packages/app/config.ts
- packages/app/menu.ts
- packages/app/updater.ts

=== TARGET COMMIT DETAIL ===
Commit SHA: ae0d16422fd768431ed3f4aa22fe58c326663398
Commit Message: Add option to disable update notifications

Co-authored-by: timche <8075074+timche@users.noreply.github.com>
Commit Diff:
```diff
diff --git a/packages/app/config.ts b/packages/app/config.ts
index 9c24a261..8be62b43 100644
--- a/packages/app/config.ts
+++ b/packages/app/config.ts
@@ -31,6 +31,7 @@ export type Config = {
 	"notifications.allowFromGoogleApps": boolean;
 	"notifications.sound": "system" | NotificationSound;
 	"updates.autoCheck": boolean;
+	"updates.showNotifications": boolean;
 	"blocker.enabled": boolean;
 	"blocker.ads": boolean;
 	"blocker.tracking": boolean;
@@ -92,6 +93,7 @@ export const config = new Store<Config>({
 		"notifications.allowFromGoogleApps": false,
 		"notifications.sound": "bell",
 		"updates.autoCheck": true,
+		"updates.showNotifications": true,
 		"blocker.enabled": true,
 		"blocker.ads": true,
 		"blocker.tracking": true,
diff --git a/packages/app/menu.ts b/packages/app/menu.ts
index 2ba3b654..b7c4189a 100644
--- a/packages/app/menu.ts
+++ b/packages/app/menu.ts
@@ -585,6 +585,14 @@ export class AppMenu {
 											showRestartDialog();
 										},
 									},
+									{
+										label: "Show Update Notifications",
+										type: "checkbox",
+										checked: config.get("updates.showNotifications"),
+										click: ({ checked }: { checked: boolean }) => {
+											config.set("updates.showNotifications", checked);
+										},
+									},
 								],
 							},
 							{
diff --git a/packages/app/updater.ts b/packages/app/updater.ts
index 757647c3..35c7f3a6 100644
--- a/packages/app/updater.ts
+++ b/packages/app/updater.ts
@@ -1,4 +1,5 @@
 import { config } from "@/config";
+import { createNotification } from "@/notifications";
 import { is } from "@electron-toolkit/utils";
 import log from "electron-log";
 import { autoUpdater } from "electron-updater";
@@ -12,22 +13,48 @@ class AppUpdater {
 		log.transports.file.level = is.dev ? "info" : "error";
 		autoUpdater.logger = log;
 
-		autoUpdater.checkForUpdatesAndNotify();
+		// Set up event handlers for manual notification control
+		this.setupEventHandlers();
+
+		// Use checkForUpdates instead of checkForUpdatesAndNotify for manual control
+		autoUpdater.checkForUpdates();
 
 		setInterval(
 			() => {
-				autoUpdater.checkForUpdatesAndNotify();
+				autoUpdater.checkForUpdates();
 			},
 			1000 * 60 * 60 * 3,
 		);
 	}
 
+	private setupEventHandlers() {
+		const showNotifications = config.get("updates.showNotifications");
+
+		if (!showNotifications) {
+			return;
+		}
+
+		autoUpdater.on("update-available", () => {
+			createNotification({
+				title: "Update Available",
+				body: "A new version is being downloaded in the background.",
+			});
+		});
+
+		autoUpdater.on("update-downloaded", () => {
+			createNotification({
+				title: "Update Ready",
+				body: "Update downloaded. It will be installed on restart.",
+			});
+		});
+	}
+
 	checkForUpdates() {
 		if (is.dev) {
 			return;
 		}
 
-		autoUpdater.checkForUpdatesAndNotify();
+		autoUpdater.checkForUpdates();
 	}
 }
 

```

=== FULL PULL REQUEST DIFF ===
```diff
diff --git a/packages/app/config.ts b/packages/app/config.ts
index 9c24a261..8be62b43 100644
--- a/packages/app/config.ts
+++ b/packages/app/config.ts
@@ -31,6 +31,7 @@ export type Config = {
 	"notifications.allowFromGoogleApps": boolean;
 	"notifications.sound": "system" | NotificationSound;
 	"updates.autoCheck": boolean;
+	"updates.showNotifications": boolean;
 	"blocker.enabled": boolean;
 	"blocker.ads": boolean;
 	"blocker.tracking": boolean;
@@ -92,6 +93,7 @@ export const config = new Store<Config>({
 		"notifications.allowFromGoogleApps": false,
 		"notifications.sound": "bell",
 		"updates.autoCheck": true,
+		"updates.showNotifications": true,
 		"blocker.enabled": true,
 		"blocker.ads": true,
 		"blocker.tracking": true,
diff --git a/packages/app/menu.ts b/packages/app/menu.ts
index 2ba3b654..b7c4189a 100644
--- a/packages/app/menu.ts
+++ b/packages/app/menu.ts
@@ -585,6 +585,14 @@ export class AppMenu {
 											showRestartDialog();
 										},
 									},
+									{
+										label: "Show Update Notifications",
+										type: "checkbox",
+										checked: config.get("updates.showNotifications"),
+										click: ({ checked }: { checked: boolean }) => {
+											config.set("updates.showNotifications", checked);
+										},
+									},
 								],
 							},
 							{
diff --git a/packages/app/updater.ts b/packages/app/updater.ts
index 757647c3..35c7f3a6 100644
--- a/packages/app/updater.ts
+++ b/packages/app/updater.ts
@@ -1,4 +1,5 @@
 import { config } from "@/config";
+import { createNotification } from "@/notifications";
 import { is } from "@electron-toolkit/utils";
 import log from "electron-log";
 import { autoUpdater } from "electron-updater";
@@ -12,22 +13,48 @@ class AppUpdater {
 		log.transports.file.level = is.dev ? "info" : "error";
 		autoUpdater.logger = log;
 
-		autoUpdater.checkForUpdatesAndNotify();
+		// Set up event handlers for manual notification control
+		this.setupEventHandlers();
+
+		// Use checkForUpdates instead of checkForUpdatesAndNotify for manual control
+		autoUpdater.checkForUpdates();
 
 		setInterval(
 			() => {
-				autoUpdater.checkForUpdatesAndNotify();
+				autoUpdater.checkForUpdates();
 			},
 			1000 * 60 * 60 * 3,
 		);
 	}
 
+	private setupEventHandlers() {
+		const showNotifications = config.get("updates.showNotifications");
+
+		if (!showNotifications) {
+			return;
+		}
+
+		autoUpdater.on("update-available", () => {
+			createNotification({
+				title: "Update Available",
+				body: "A new version is being downloaded in the background.",
+			});
+		});
+
+		autoUpdater.on("update-downloaded", () => {
+			createNotification({
+				title: "Update Ready",
+				body: "Update downloaded. It will be installed on restart.",
+			});
+		});
+	}
+
 	checkForUpdates() {
 		if (is.dev) {
 			return;
 		}
 
-		autoUpdater.checkForUpdatesAndNotify();
+		autoUpdater.checkForUpdates();
 	}
 }
 

```

=== INSTRUCTIONS FOR YOUR ANALYSIS ===
Provide a comprehensive, high-quality analysis structured in Markdown format in a downloadable file. Focus on:
1. **Summary of Intent**: What is the core problem being solved or feature being added?
2. **Chain of Thought & Logical Sequence**: Reconstruct the developer's step-by-step progression.
   - E.g., 'To achieve X, the developer first defined interface Y, then updated implementation Z, and finally wired it into UI A.'
3. **Key Design Decisions**: Highlight why they chose this specific design or pattern.
4. **Detailed Code Walkthrough**: Explain key parts of the diff and their functional purpose.
5. **Insights / Potential Edge Cases**: Point out any potential side-effects, test cases needed, or architectural implications.
6. **Do not look ahead**: If you are given a specific commit of a pr, only run your run analysis up to that point. Do not run your analysis further than that point.

Write the analysis now:
