# Deploy to Railway

How to put your own copy of the planner online with [Railway](https://railway.com).

```
Your GitHub repo  ->  Railway project  ->  https://your-name.up.railway.app
                          |
                          +-- service    runs the app
                          +-- variables  passwords and settings
                          +-- volume     keeps the signups
```

Railway changes its screens now and then, so a button may have a slightly different name.

## Before you start

- A GitHub account with a copy (fork) of this repo.
- A [MightPulse](https://mightpulse.com) API key, for looking up player names.
- A password manager, or another safe place for two passwords.
- Railway starts you on a trial. To keep the site running after it ends, you need a paid plan (Hobby was $5 a month in December 2026).

## 1. Make the Railway account

1. Sign in to GitHub with the account that **owns the repo**.
2. Go to [railway.com](https://railway.com) and choose to log in with GitHub.

> Railway uses whichever GitHub account your browser is signed in to. If you have more than one, check before you click. The wrong one gives you a separate, empty Railway account.

## 2. Make an empty project and an empty service

1. Create a **New Project** and choose **Empty Project**.
2. Add an **Empty Service** and give it a name, such as `kvk-slots`.

Don't connect the repo yet. Railway starts building as soon as it's connected, and the passwords and storage should be in place first.

## 3. Add the variables

1. Make two random passwords. Run this once for each. It copies the password to the clipboard on a Mac:

   ```bash
   openssl rand -hex 32 | pbcopy
   ```

   On other systems, leave off `| pbcopy` and copy what it prints.

2. Open the service, then **Variables**, then **RAW Editor**.
3. Paste this and replace everything in `<...>`:

   ```
   SECRET_KEY=<first random password>
   SUPERADMIN_SECRET=<second random password>
   CREATE_EVENT_KEY=<passphrase for creating events>
   MIGHTPULSE_API_KEY=<your MightPulse key>
   MIN_SLOTS_PER_DAY=6
   SESSION_COOKIE_SECURE=true
   TRUST_PROXY_HEADERS=true
   CLIENT_IP_HEADER=X-Real-IP
   DATABASE_PATH=/app/data/planner.db
   ```

4. Save `SUPERADMIN_SECRET` and `CREATE_EVENT_KEY` in your password manager.

| Variable | What it does |
|---|---|
| `SECRET_KEY` | Protects logins. Nobody needs to type it. **Never leave it out:** the fallback is public in the code, so anyone could fake an admin login |
| `SUPERADMIN_SECRET` | Your password for the super admin page. **Never leave it out,** for the same reason |
| `CREATE_EVENT_KEY` | People must type this to create an event. If it's missing, a new site lets anyone create events |
| `MIGHTPULSE_API_KEY` | Looks up player names |
| `MIN_SLOTS_PER_DAY` | Fewest 30-minute slots a player must pick for each day. 6 is 3 hours |
| `SESSION_COOKIE_SECURE` | Sends login cookies over HTTPS only |
| `TRUST_PROXY_HEADERS` | Makes the app's links start with `https` |
| `CLIENT_IP_HEADER` | Tells visitors apart, so one person can't use up everyone's request limit |
| `DATABASE_PATH` | Where signups are saved. It must be inside the volume from step 4 |

You can skip these:

- `ENABLE_SCREENSHOT_UPLOAD`: off unless you set it to `true`. Leave it off, because uploads aren't saved in the volume.
- Anything with `TCP_PROXY` in the name: that's for databases, not websites.

## 4. Add the volume

1. Right-click an empty part of the project canvas and add a **Volume**.
2. Attach it to your service.
3. Set the mount path to exactly `/app/data`.

> **Don't skip this.** Without the volume, every update erases all events and signups.

## 5. Connect the GitHub repo

1. In the service, open **Settings**, then **Source**, and choose **Connect Repo**.
2. When GitHub asks for access, pick **Only select repositories** and choose just this repo.
3. Select the repo, then set the **branch** to the one you want live. For this fork, that's `se/combined`, not `master`.

## 6. Deploy

1. Review the waiting changes and click **Deploy**.
2. Wait for the deployment to show as successful. Railway builds it from the `Dockerfile`, so there are no build commands to enter.

## 7. Set the web address

1. In the service, open **Settings**, then **Networking**.
2. Under **Public Networking**, choose **Generate Domain**. If it asks for a port, enter `5000`.
3. Edit the generated address to something short, such as `kvk-slots`. You get `https://kvk-slots.up.railway.app` if nobody else has that name.

The address doesn't have to match the repo name. Skip **TCP Proxy**.

## 8. Check that it works

1. Open the address. It should start with `https`, and the create form should ask for a passphrase.
2. Log in at `https://<your-address>/superadmin?secret=<SUPERADMIN_SECRET>`. Don't share that link, because it has your password in it.
3. Create a test event. Open its player link and send in a test signup.
4. **Check the storage:** redeploy from the latest deployment's menu, then make sure the test event is still there. If it's gone, go back to step 4 before real players sign up.

## Later on

- **Update the site:** push to the connected branch. Railway builds and deploys it by itself.
- **Change a password or setting:** edit it in **Variables**, then deploy the change.
- **Open or close things:** the super admin page controls who can create events and can pause all signups. Leaders can close signups for their own event from its admin page.

## If something goes wrong

| Problem | Check |
|---|---|
| "Application failed to respond", or a 502 error | The port in step 7 is `5000`, and the latest deployment succeeded |
| Events disappear after an update | The volume is attached at `/app/data`, and `DATABASE_PATH` is `/app/data/planner.db` |
| The site shows an old version | The connected branch is the right one |
| Player names don't load | `MIGHTPULSE_API_KEY` is set and correct |
| Links start with `http` | `TRUST_PROXY_HEADERS` is `true` |
| Repo doesn't show up in Railway | You're signed in with the right GitHub account, and Railway has access to the repo |
