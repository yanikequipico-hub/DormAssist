<template>
  <div class="auth">
    <header>
      <img src="/favicon.svg" alt="" width="40" height="40" />
      <div><strong>DormAssist</strong><p class="muted small">Better Living. Smarter Maintenance.</p></div>
    </header>
    <main class="card"><RouterView /></main>
    <p class="muted small note">For maintenance requests only. In an emergency, call your local emergency number.</p>
  </div>
</template>

<style scoped>
.auth { display: grid; align-content: center; justify-items: center; gap: 20px; min-height: 100vh; padding: 32px 16px; }
header { display: flex; align-items: center; gap: 12px; }
header strong { font-size: 20px; line-height: 1.2; }
main { width: 100%; max-width: 460px; padding: 28px; }
.note { max-width: 460px; text-align: center; }
</style>
