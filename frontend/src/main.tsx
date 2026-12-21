import { useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";

import { api, ApiError, getToken, signIn, signOut } from "./api";
import { Workspace } from "./workspace";
import "./styles.css";

function Register() {
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<{ text: string; success: boolean } | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    setPending(true);
    setNotice(null);

    try {
      const response = await fetch("/api/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ login: fields.get("login"), password: fields.get("password") }),
      });
      const result = await response.json();

      if (!response.ok) {
        const text = typeof result.detail === "string" ? result.detail : "Регистрация не удалась.";
        setNotice({ text, success: false });
        return;
      }

      form.reset();
      setNotice({ text: result.message, success: true });
    } catch {
      setNotice({ text: "Не удалось связаться с сервером. Попробуйте ещё раз.", success: false });
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="card">
      <h1>Регистрация</h1>
      <form onSubmit={submit}>
        <div className="field">
          <label htmlFor="login">Логин</label>
          <input
            id="login"
            name="login"
            autoComplete="username"
            minLength={3}
            maxLength={32}
            aria-describedby="login-hint"
            required
          />
          <small id="login-hint">3–32 символа. Латинские буквы, цифры и символы . _ -</small>
        </div>
        <div className="field">
          <label htmlFor="password">Пароль</label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="new-password"
            minLength={8}
            aria-describedby="password-hint"
            required
          />
          <small id="password-hint">
            От 8 символов, включая заглавную и строчную буквы, цифру и специальный символ.
          </small>
        </div>
        <button type="submit" disabled={pending}>
          {pending ? "Создаём учётную запись…" : "Зарегистрироваться"}
        </button>
      </form>
      <div aria-live="polite">
        {notice && <p className={notice.success ? "notice success" : "notice error"}>{notice.text}</p>}
      </div>
      <p className="auth-link"><a href="/login">Войти в аккаунт</a></p>
    </section>
  );
}

function Login() {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    try {
      const result = await api<{ access_token: string }>("/login", {
        method: "POST",
        body: JSON.stringify({ login: fields.get("login"), password: fields.get("password") }),
      });
      signIn(result.access_token);
    } catch (error) {
      setError(error instanceof ApiError ? error.message : "Не удалось связаться с сервером.");
      setPending(false);
    }
  }

  return (
    <section className="card">
      <h1>Вход в аккаунт</h1>
      <form onSubmit={submit}>
        <label className="field">
          Логин
          <input name="login" autoComplete="username" required maxLength={32} />
        </label>
        <label className="field">
          Пароль
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
        <button type="submit" disabled={pending}>{pending ? "Входим…" : "Войти"}</button>
      </form>
      {error && <p className="notice error" role="alert">{error}</p>}
      <p className="auth-link"><a href="/register">Зарегистрироваться</a></p>
    </section>
  );
}

function App() {
  const page = window.location.pathname.replace(/\/$/, "");
  const signedIn = Boolean(getToken());

  return (
    <>
      <header className="site-header">
        <a href="/">CompanyTasks</a>
        <nav className="actions" aria-label="Аккаунт">
          {signedIn ? (
            <button type="button" className="secondary" onClick={signOut}>Выйти</button>
          ) : (
            <>
              <a href="/login" aria-current={page === "/login" ? "page" : undefined}>Вход</a>
              <a href="/register" aria-current={page === "/register" ? "page" : undefined}>Регистрация</a>
            </>
          )}
        </nav>
      </header>
      <main>
        {page === "/register" ? <Register /> : page === "/login" ? <Login /> : signedIn ? <Workspace /> : (
          <section className="card">
            <h1>Задачи сотрудников</h1>
            <div className="actions">
              <a className="primary-link" href="/login">Войти</a>
              <a href="/register">Зарегистрироваться</a>
            </div>
          </section>
        )}
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
