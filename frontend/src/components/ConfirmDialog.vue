<script setup>
import BaseDialog from '@/components/BaseDialog.vue'
import { answerConfirmation, confirmation } from '@/services/notifications'
</script>

<template>
  <BaseDialog :open="confirmation.open" :title="confirmation.title" width="440px" @close="answerConfirmation(false)">
    <div class="stack-small">
      <p>{{ confirmation.message }}</p>
      <div class="form-actions">
        <button type="button" class="button" @click="answerConfirmation(false)">Go back</button>
        <button
          type="button" class="button" :class="confirmation.danger ? 'danger' : 'primary'"
          @click="answerConfirmation(true)"
        >
          {{ confirmation.action }}
        </button>
      </div>
    </div>
  </BaseDialog>
</template>
