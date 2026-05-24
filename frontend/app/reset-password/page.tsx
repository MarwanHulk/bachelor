'use client';

import { Suspense, useEffect, useState, type FormEvent } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { confirmPasswordReset } from '@/lib/api';

function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const uid = searchParams.get('uid') || '';
  const token = searchParams.get('token') || '';

  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    if (!uid || !token) {
      setError(
        'This reset link is missing its uid or token. Please request a new reset email.'
      );
    }
  }, [uid, token]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!uid || !token) {
      return;
    }
    if (newPassword.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    try {
      setIsSubmitting(true);
      setError('');
      const response = await confirmPasswordReset(uid, token, newPassword);
      setSuccess(response.detail || 'Password has been reset. You can log in now.');
      setNewPassword('');
      setConfirmPassword('');
      setTimeout(() => router.push('/'), 2500);
    } catch (resetError) {
      const message =
        resetError instanceof Error ? resetError.message : 'Reset failed.';
      setError(message || 'Reset link is invalid or has expired.');
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="pageShell">
      <section className="heroSection">
        <div className="heroCopy">
          <p className="eyebrow">Account</p>
          <h1>Choose a new password.</h1>
          <p className="heroText">
            Set a new password for your account. After resetting, sign in with your
            new password.
          </p>
          <div className="heroMetaRow">
            <Link className="ghostButton" href="/">
              Back to login
            </Link>
          </div>
        </div>

        <form className="uploadCard authCard" onSubmit={handleSubmit}>
          {success ? (
            <>
              <h2>Password updated.</h2>
              <p className="muted">{success}</p>
              <Link className="primaryButton" href="/">
                Go to login
              </Link>
            </>
          ) : (
            <>
              <label className="fieldGroup">
                <span>New password</span>
                <input
                  className="textInput"
                  type="password"
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  placeholder="Minimum 8 characters"
                  required
                  disabled={!uid || !token || isSubmitting}
                />
              </label>
              <label className="fieldGroup">
                <span>Confirm new password</span>
                <input
                  className="textInput"
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  placeholder="Repeat new password"
                  required
                  disabled={!uid || !token || isSubmitting}
                />
              </label>
              <button
                className="primaryButton"
                type="submit"
                disabled={!uid || !token || isSubmitting}
              >
                {isSubmitting ? 'Resetting...' : 'Reset password'}
              </button>
              {error ? <p className="errorText">{error}</p> : null}
            </>
          )}
        </form>
      </section>
    </main>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense
      fallback={
        <main className="pageShell">
          <section className="emptyState">
            <h3>Loading reset form</h3>
          </section>
        </main>
      }
    >
      <ResetPasswordForm />
    </Suspense>
  );
}
