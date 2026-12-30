import { machine } from "./avr";
let timer: number | undefined, run: ReturnType<typeof machine> | undefined;
let button = false,
  volts = 0;
onmessage = ({ data }) => {
  try {
    if (data.input) {
      button = data.button;
      volts = data.volts;
      return;
    }
    clearInterval(timer);
    if (data.hex) run = machine(data.hex);
    if (data.play && run)
      timer = self.setInterval(() => {
        try {
          self.postMessage(run!(160000, button, volts));
        } catch (e) {
          clearInterval(timer);
          self.postMessage({ error: String(e) });
        }
      }, 10);
  } catch (e) {
    self.postMessage({ error: String(e) });
  }
};
