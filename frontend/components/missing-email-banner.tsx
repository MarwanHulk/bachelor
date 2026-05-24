'use client';

import { useState, type FormEvent } from 'react';
import { setEmail, type User } from '@/lib/api';

type Props = {
  token: string;
  onUpdated: (user: User) => void;
};

export function MissingEmailBanner({ token, onUpdated }: Props) {
  const [value, setValue] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = value.trim();
    if (!trimmed) {
      setError('Please enter your email address.');
      return;
    }

    try {
      setIsSaving(true);
      setError('');
      const response = await setEmail(trimmed, token);
      onUpdated(response.user);
    } catch (saveError) {
      setError(
        saveError instanceof Error ? saveError.message : 'Could not save your email.'
      );
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <section className="emptyState" style={{ padding: 24, marginBottom: 24 }}>
      <h3>Add your email</h3>
      <p className="muted">
        Your account has no email on file. We use it to send task assignments and
        password reset links. Add one to keep getting notifications.
      </p>
      <form onSubmit={handleSubmit} className="recordActions" style={{ marginTop: 12 }}>
        <input
          className="textInput"
          type="email"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          placeholder="you@example.com"
          required
          style={{ flex: '1 1 240px' }}
        />
        <button className="primaryButton" type="submit" disabled={isSaving}>
          {isSaving ? 'Saving...' : 'Save email'}
        </button>
      </form>
      {error ? <p className="errorText">{error}</p> : null}
    </section>
  );
}
