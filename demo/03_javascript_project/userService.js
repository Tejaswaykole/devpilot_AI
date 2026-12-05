export function getUserEmail(user) {
  return user.profile.email; // Undefined property access if profile is missing
}

export async function fetchUserAsync(id) {
  if (!id) {
    return Promise.reject(new Error('User ID is required'));
  }
  return { id, name: 'Demo User' };
}
