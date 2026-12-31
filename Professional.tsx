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
  const [refs, select] = useState<string[]>([]);
  const [note, say] = useState("");
  async function archive(target?: string) {
    run(true);
    say(
      target
        ? "Placing, routing and checking the carrier…"
        : "Checking block pins, ERC and layout parity…",
    );
    try {
      const data = await (
        await request(
          target
            ? { action: "carrierCopy", target }
            : {
                action: "hierarchy",
                board,
                sheet: draft(),
                children: refs,
              },
        )
      ).json();
      if (!data.download)
        throw Error(data.error || "Unable to export the project");
      const link = document.createElement("a");
      link.download = target ? target + "-review.zip" : "studio-hierarchy.zip";
      link.href = URL.createObjectURL(
        new Blob([
          Uint8Array.from(atob(data.download), (c) => c.charCodeAt(0)),
        ]),
      );
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
      say(
        (target ? "Carrier for review · ERC " : "Hierarchical copy · ERC ") +
          data.erc +
          " · DRC " +
          data.findings +
          " · open " +
          data.opens +
          ". Extract into a new folder before opening board.kicad_pro.",
      );
    } catch (e) {
      say(String(e));
    } finally {
      run(false);
    }
  }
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
      <button
        disabled={busy}
        onClick={() => {
          select([]);
          say("");
          modal.current?.showModal();
        }}
      >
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
        <div className="proTitle">
          <div>
            <h2>Professional workspace</h2>
            <small>KiCad 9 · local project tools</small>
          </div>
          <button disabled={working} onClick={() => modal.current?.close()}>
            Return to Basic
          </button>
        </div>
        <p role="status">
          {note ||
            (native
              ? "Close other editors before opening a trusted project."
              : "Native editors require Windows. Project exports are available here.")}
        </p>
        <div className="proColumns">
          <div>
            <fieldset disabled={!native || working}>
              <legend>Projects</legend>
              <button
                className="primary"
                disabled={!board}
                onClick={() => launch("professional")}
              >
                Continue from Basic in a new folder
              </button>
              <p>
                Checks sheet pins, ERC and parity. Review open nets and DRC in
                the bundled PCB editor.
              </p>
              <button onClick={() => launch("manager")}>
                Back up and open a KiCad project
              </button>
              <p>
                Save both editors after F8. For a linked flat project, use Sheet
                → Compare native pair to review the changes.
              </p>
              <div>
                <button onClick={() => launch("gerber")}>Gerber viewer</button>
                <button onClick={() => launch("calculator")}>
                  PCB calculator
                </button>
              </div>
            </fieldset>
            <details>
              <summary>Create hierarchical project copy</summary>
              <p>
                Start with a generated Basic board. Choose the parts to move
                onto the Circuit child sheet. Shared nets become sheet pins.
                Keep at least one part on the parent. The copy includes editable
                local symbol and footprint libraries and retains the existing
                routing. Changes stay in the copy.
              </p>
              <fieldset disabled={working} className="groupParts">
                {draft().parts.map((p) => (
                  <label key={p.ref}>
                    <input
                      type="checkbox"
                      checked={refs.includes(p.ref)}
                      onChange={(e) =>
                        select(
                          e.target.checked
                            ? [...refs, p.ref]
                            : refs.filter((r) => r !== p.ref),
                        )
                      }
                    />
                    {p.ref} · {p.value}
                  </label>
                ))}
                <button
                  onClick={() => archive()}
                  disabled={
                    !board ||
                    !refs.length ||
                    refs.length >= draft().parts.length
                  }
                >
                  Export two-sheet project
                </button>
              </fieldset>
            </details>
          </div>
          <div>
            <fieldset disabled={working}>
              <legend>UART evaluation carriers</legend>
              <p>
                Routed two-layer projects with reset, boot, GPIO4, UART and
                ground plane. External regulated 3.3 V only.
              </p>
              {["ESP32", "ESP32-S3", "S3 audio"].map((name, i) => {
                const op = i === 2 ? "audioS3" : i ? "carrierS3" : "carrier32";
                return (
                  <div className="moduleRow" key={op}>
                    <b>{name}</b>
                    <button
                      onClick={() => archive(op)}
                      aria-label={"Download " + name + " review project"}
                    >
                      ↓ Project ZIP
                    </button>
                    <button
                      disabled={!native}
                      onClick={() => launch(op)}
                      aria-label={"Open " + name + " carrier"}
                    >
                      Open
                    </button>
                  </div>
                );
              })}
              <p>
                S3 audio is a bench interface for external INMP441 and MAX98357A
                breakout boards. No DSP or medical qualification. Use a dummy
                load only. Review DRAFT.txt, antenna overhang, footprint
                differences and 0.20 mm drill capability. No USB, RF or hardware
                qualification.
              </p>
            </fieldset>
            <details>
              <summary>Unwired module starters</summary>
              <fieldset disabled={!native || working}>
                <p>
                  Symbol, footprint and antenna keepout only. Complete the
                  electrical design before use.
                </p>
                <button onClick={() => launch("esp32")}>ESP32-WROOM-32E</button>
                <button onClick={() => launch("esp32s3")}>
                  ESP32-S3-WROOM-1
                </button>
              </fieldset>
            </details>
          </div>
        </div>
        <p>
          Use a dedicated folder. Keep native project files as the master. Basic
          exports use separate rules.
        </p>
      </dialog>
    </>
  );
}
