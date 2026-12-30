import React, { useRef, useState } from "react";
import { native, request } from "./bridge";
import { draft } from "./Sheet";

export function Professional({
  board,
  busy,
}: {
  board?: string;
  busy: boolean;
}) {
  const modal = useRef<HTMLDialogElement>(null);
  const [working, run] = useState(false);
  const [note, say] = useState("");
  async function launch(action: string) {
    run(true);
    say("Finish and close the native windows to return here.");
    try {
      const response = await request(
        action === "professional"
          ? { action, board, sheet: draft() }
          : { action },
      );
      const info = await response.json();
      say(info.error || info.note || "No result from the desktop host.");
    } catch (e) {
      say(String(e));
    } finally {
      run(false);
    }
  }
  return (
    <>
      <button disabled={busy} onClick={() => modal.current?.showModal()}>
        Basic / Professional
      </button>
      <dialog
        className="professional"
        aria-label="Professional mode"
        ref={modal}
        onCancel={(e) => {
          if (working) e.preventDefault();
        }}
      >
        <h2>Professional · KiCad 9</h2>
        <p>
          Use a dedicated local project folder. Close other editors first. Open
          only trusted designs.
        </p>
        {!native && (
          <p>
            Native tools require the Windows desktop build. Basic mode is
            available here.
          </p>
        )}
        <fieldset disabled={!native || working}>
          <button
            className="primary"
            disabled={!board}
            onClick={() => launch("professional")}
          >
            Continue from Basic in a new folder
          </button>
          <p>
            Checks the current Sheet against the PCB. Uses default project
            rules. Unrouted nets and DRC findings may remain. Basic keeps its
            own copy.
          </p>
          <button onClick={() => launch("manager")}>
            Back up and open a KiCad project
          </button>
          <p>
            Project Manager opens both editors in the same project. Use
            Schematic Editor for hierarchy, symbols and SPICE. Use Update PCB
            from Schematic (F8) to review changes before applying.
          </p>
          <p>
            Open PCB Editor for footprint libraries, stack-up, rules,
            interactive routing, pairs, tuning and zones. Use Alt+3 for 3D.
            Component bodies require matching models.
          </p>
          <div>
            <button onClick={() => launch("gerber")}>Gerber viewer</button>
            <button onClick={() => launch("calculator")}>PCB calculator</button>
          </div>
          <h3>UART evaluation carriers · engineering review</h3>
          <div>
            <button onClick={() => launch("carrier32")}>ESP32 carrier</button>
            <button onClick={() => launch("carrierS3")}>
              ESP32-S3 carrier
            </button>
          </div>
          <p>
            External regulated 3.3 V only. Includes reset, boot, UART, GPIO4 and
            a ground pour. Requires 0.20 mm drills. Inspect the antenna
            overhang, local silkscreen changes and DRAFT.txt before use. No USB
            or RF qualification.
          </p>
          <h3>Module drafts · not for fabrication</h3>
          <div>
            <button onClick={() => launch("esp32")}>ESP32-WROOM-32E</button>
            <button onClick={() => launch("esp32s3")}>ESP32-S3-WROOM-1</button>
          </div>
          <p>
            Creates a matching symbol and footprint with antenna keepout.
            Unwired module only. Design the supply, boot and programming
            circuits. Resolve ERC and DRC findings before use.
          </p>
        </fieldset>
        <p role="status">{note}</p>
        <p>
          Keep the native folder as the master. For a linked flat sheet use
          Sheet → Compare native pair after F8. For carriers import a saved PCB
          for inspection only. Never overwrite the master with a Basic export.
        </p>
        <button disabled={working} onClick={() => modal.current?.close()}>
          Return to Basic
        </button>
      </dialog>
    </>
  );
}
