export default function About() {
  return (
    <div className="max-w-3xl mx-auto px-5 py-14">
      <h1 className="font-display font-bold text-3xl">About CampusVision AI</h1>

      <h2 className="font-display font-bold text-xl mt-10">Project objective</h2>
      <p className="mt-4 text-lg text-graphite">
        CampusVision AI turns a campus sketch into a rendered image while keeping the sketch layout. It uses pretrained Stable Diffusion 1.5 and ControlNet; neither model was trained or fine-tuned by this project.
      </p>

      <h2 className="font-display font-bold text-xl mt-10">How it works</h2>
      <p className="mt-3 text-graphite">
        Stable Diffusion creates an image by removing noise step by step, guided by a text prompt. ControlNet adds a second input: the outline of your sketch, which acts like a stencil. Text decides what is drawn and the stencil decides where.
      </p>
      <p className="mt-3 text-graphite">
        Before generation the server checks the upload, resizes it so both sides are multiples of 8, and converts it into a white-on-black line map. Scribble mode suits hand drawings. Canny mode suits clean digital line art.
      </p>

      <h2 className="font-display font-bold text-xl mt-10">Pretrained models</h2>
      <p className="mt-3 text-graphite">
        The project uses Stable Diffusion 1.5 and ControlNet checkpoints published by their authors. We did not train or fine-tune them.
      </p>

      <h2 className="font-display font-bold text-xl mt-10">Settings in the workspace</h2>
      <dl className="mt-3 space-y-3 text-graphite">
        <div><dt className="font-semibold text-ink">Prompt guidance</dt><dd>How closely the image follows your text.</dd></div>
        <div><dt className="font-semibold text-ink">Sketch strength</dt><dd>How closely the image follows your lines. Raise it if the layout drifts.</dd></div>
        <div><dt className="font-semibold text-ink">Seed</dt><dd>The same sketch, prompt and seed give the same image on the same machine.</dd></div>
        <div><dt className="font-semibold text-ink">Quality</dt><dd>Draft, standard and high use more denoising steps, which take longer.</dd></div>
      </dl>

      <h2 className="font-display font-bold text-xl mt-10">Limitations</h2>
      <ul className="mt-3 space-y-2 text-graphite list-disc pl-5">
        <li>The output can drift from the sketch, and rough lines can be misread.</li>
        <li>Results are judged by eye. No accuracy score is claimed.</li>
        <li>Speed depends on the machine running the backend.</li>
        <li>Renders are for visualization only, not for construction or planning decisions.</li>
      </ul>

      <h2 className="font-display font-bold text-xl mt-10">Built with</h2>
      <p className="mt-3 text-graphite">
        PyTorch, Hugging Face Diffusers, OpenCV and Pillow for the AI and image work. FastAPI for the server. React, Vite and Tailwind CSS for this interface.
      </p>

      <h2 className="font-display font-bold text-xl mt-10">Team 9</h2>
      <ol className="mt-3 space-y-2 text-graphite list-decimal pl-5">
        <li><span className="font-semibold text-ink">S V Ch Siddardha</span> - AP24110011914 - Backend Developer & AI Integration</li>
        <li><span className="font-semibold text-ink">Patnashetty Harshitha</span> - AP24110010144 - Documentation & Dataset Management</li>
        <li><span className="font-semibold text-ink">Saiakshaya Boyapati</span> - AP24110010078 - AI/ML Research, Testing & Evaluation</li>
        <li><span className="font-semibold text-ink">Mehanth Chagantipati</span> - AP24110010093 - Frontend Developer</li>
      </ol>
    </div>
  )
}
