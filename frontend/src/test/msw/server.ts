import { setupServer } from 'msw/node';
import { realApiHandlers } from './handlers';

export const server = setupServer(...realApiHandlers);
