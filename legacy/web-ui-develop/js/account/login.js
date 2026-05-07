const form = document.getElementById('loginForm');
const errorMessage = document.getElementById('errorMessage');
const submitBtn = document.getElementById('submitBtn');

form.addEventListener('submit', async (event) => {
  event.preventDefault();

  const username = document.getElementById('username').value;
  const password = document.getElementById('password').value;

  errorMessage.classList.remove('show');
  submitBtn.disabled = true;
  submitBtn.textContent = 'Signing in...';

  try {
    const response = await fetch('/auth/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ username, password }),
    });

    if (response.ok) {
      window.location.href = '/';
      return;
    }

    const errorMsg = await getAuthErrorMessage(response, 'Login failed');
    errorMessage.textContent = errorMsg;
    errorMessage.classList.add('show');
  } catch (error) {
    errorMessage.textContent = getAuthNetworkErrorMessage(error);
    errorMessage.classList.add('show');
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = 'Sign In';
  }
});
