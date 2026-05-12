<template>
  <div class="page">
    <header class="page-header">
      <h1>Devices</h1>
      <p class="description">Monitor board and host availability, health, and reservation status.</p>
    </header>
    <div class="page-content">
      <p style="color: #6b7280">Devices page coming soon.</p>
    </div>
  </div>
</template>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.page-header {
  border-bottom: 1px solid #e5e7eb;
  padding-bottom: 1.5rem;
}

.page-header h1 {
  margin: 0 0 0.5rem 0;
  font-size: 2rem;
  font-weight: 700;
  color: #1f2937;
}

.description {
  margin: 0;
  color: #6b7280;
  font-size: 1rem;
}

.page-content {
  min-height: 400px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
