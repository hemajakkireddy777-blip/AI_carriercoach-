/**
 * AI Career Coach & Mock Interviewer
 * Interview Studio Controller: Question Progression, Voice Input (STT), Text-to-Speech (TTS), Evaluation
 */

const InterviewController = {
  interviewId: null,
  questions: [],
  currentIndex: 0,
  isRecording: false,
  recognition: null,
  speechSynth: window.speechSynthesis || null,
  currentUtterance: null,
  autoSpeak: false,

  init() {
    this.bindEvents();
    this.initSpeechRecognition();
  },

  bindEvents() {
    // Submit Answer Button
    const submitBtn = document.getElementById('submit-answer-btn');
    if (submitBtn) {
      submitBtn.addEventListener('click', () => this.submitAnswer());
    }

    // Next Question Button
    const nextBtn = document.getElementById('next-question-btn');
    if (nextBtn) {
      nextBtn.addEventListener('click', () => this.advanceToNextQuestion());
    }

    // View Final Report Button
    const viewReportBtn = document.getElementById('view-final-report-btn');
    if (viewReportBtn) {
      viewReportBtn.addEventListener('click', () => this.openFinalReport());
    }

    // Hint Toggle
    const hintBtn = document.getElementById('toggle-hint-btn');
    if (hintBtn) {
      hintBtn.addEventListener('click', () => this.toggleHint());
    }

    // TTS Buttons
    const speakBtn = document.getElementById('speak-question-btn');
    if (speakBtn) {
      speakBtn.addEventListener('click', () => this.speakCurrentQuestion());
    }

    const stopSpeakBtn = document.getElementById('stop-speak-btn');
    if (stopSpeakBtn) {
      stopSpeakBtn.addEventListener('click', () => this.stopSpeaking());
    }

    const autoSpeakCheckbox = document.getElementById('auto-speak-toggle');
    if (autoSpeakCheckbox) {
      autoSpeakCheckbox.addEventListener('change', e => {
        this.autoSpeak = e.target.checked;
      });
    }

    // Answer Textarea Word Counter
    const answerTextarea = document.getElementById('answer-textarea');
    if (answerTextarea) {
      answerTextarea.addEventListener('input', () => {
        const text = answerTextarea.value.trim();
        const words = text ? text.split(/\s+/).length : 0;
        const counterEl = document.getElementById('answer-word-counter');
        if (counterEl) {
          counterEl.textContent = `${words} words (${text.length} chars)`;
        }
      });
    }

    // Microphone Voice Input Button
    const micBtn = document.getElementById('mic-toggle-btn');
    if (micBtn) {
      micBtn.addEventListener('click', () => this.toggleMicrophone());
    }
  },

  // ============================================================================
  // Session Loader
  // ============================================================================
  loadSession(interviewData) {
    this.interviewId = interviewData.interview_id;
    this.questions = interviewData.questions || [];
    this.currentIndex = 0;

    // Reset UI cards
    document.getElementById('evaluation-result-container').style.display = 'none';
    document.getElementById('answer-studio-container').style.display = 'block';

    this.renderCurrentQuestion();
  },

  renderCurrentQuestion() {
    const q = this.questions[this.currentIndex];
    if (!q) return;

    // Stop ongoing speech
    this.stopSpeaking();

    // Update Progress Indicators
    const total = this.questions.length;
    const currentNum = this.currentIndex + 1;
    const percent = Math.round((currentNum / total) * 100);

    const progressLabel = document.getElementById('studio-progress-label');
    const progressBar = document.getElementById('studio-progress-bar');
    if (progressLabel) progressLabel.textContent = `Question ${currentNum} of ${total}`;
    if (progressBar) progressBar.style.width = `${percent}%`;

    // Category & Context
    const catBadge = document.getElementById('question-category-badge');
    const srcBadge = document.getElementById('question-source-badge');
    if (catBadge) catBadge.textContent = q.category || 'Technical';
    if (srcBadge) srcBadge.textContent = q.context_source || 'Role Competency';

    // Question Text
    const qTextEl = document.getElementById('current-question-text');
    if (qTextEl) qTextEl.textContent = q.question_text;

    // Reset Answer Area
    const answerTextarea = document.getElementById('answer-textarea');
    if (answerTextarea) {
      answerTextarea.value = '';
      answerTextarea.disabled = false;
    }
    const counterEl = document.getElementById('answer-word-counter');
    if (counterEl) counterEl.textContent = '0 words (0 chars)';

    // Reset Hint
    const hintBox = document.getElementById('question-hint-box');
    if (hintBox) {
      hintBox.style.display = 'none';
      const keyPoints = q.ideal_key_points || [];
      hintBox.innerHTML = `
        <strong>💡 Key Architectural / Technical Concepts to Address:</strong>
        <ul style="padding-left: 1.2rem; margin-top: 0.4rem;">
          ${keyPoints.map(kp => `<li>${kp}</li>`).join('')}
        </ul>
      `;
    }

    // Toggle View Cards
    document.getElementById('evaluation-result-container').style.display = 'none';
    document.getElementById('answer-studio-container').style.display = 'block';

    // Auto-speak if enabled
    if (this.autoSpeak) {
      this.speakCurrentQuestion();
    }
  },

  // ============================================================================
  // Web Speech API: Text-to-Speech (TTS)
  // ============================================================================
  speakCurrentQuestion() {
    if (!this.speechSynth) {
      window.showToast('Text-to-speech is not supported in this browser.', 'warning');
      return;
    }

    const q = this.questions[this.currentIndex];
    if (!q) return;

    this.stopSpeaking();

    const utterance = new SpeechSynthesisUtterance(q.question_text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;

    // Pick a natural English voice if available
    const voices = this.speechSynth.getVoices();
    const englishVoice = voices.find(v => v.lang.startsWith('en') && (v.name.includes('Natural') || v.name.includes('Google') || v.name.includes('Samantha')));
    if (englishVoice) {
      utterance.voice = englishVoice;
    }

    this.currentUtterance = utterance;
    this.speechSynth.speak(utterance);
  },

  stopSpeaking() {
    if (this.speechSynth && this.speechSynth.speaking) {
      this.speechSynth.cancel();
    }
  },

  // ============================================================================
  // Web Speech API: Speech-to-Text (Voice Microphone)
  // ============================================================================
  initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      const micBtn = document.getElementById('mic-toggle-btn');
      if (micBtn) {
        micBtn.title = 'Voice input not supported in this browser. Please use Chrome or Edge.';
      }
      return;
    }

    this.recognition = new SpeechRecognition();
    this.recognition.continuous = true;
    this.recognition.interimResults = true;
    this.recognition.lang = 'en-US';

    this.recognition.onstart = () => {
      this.isRecording = true;
      const micBtn = document.getElementById('mic-toggle-btn');
      const indicator = document.getElementById('voice-status-indicator');
      if (micBtn) {
        micBtn.classList.add('recording');
        micBtn.innerHTML = '⏹️ Stop Listening';
      }
      if (indicator) indicator.classList.add('active');
    };

    this.recognition.onresult = event => {
      let finalTranscript = '';
      for (let i = event.resultIndex; i < event.results.length; ++i) {
        if (event.results[i].isFinal) {
          finalTranscript += event.results[i][0].transcript + ' ';
        }
      }

      if (finalTranscript) {
        const textarea = document.getElementById('answer-textarea');
        if (textarea) {
          textarea.value = (textarea.value + ' ' + finalTranscript).trim();
          textarea.dispatchEvent(new Event('input'));
        }
      }
    };

    this.recognition.onerror = event => {
      console.warn('Speech recognition error:', event.error);
      this.stopRecording();
      if (event.error === 'not-allowed') {
        window.showToast('Microphone access was denied.', 'error');
      }
    };

    this.recognition.onend = () => {
      this.stopRecording();
    };
  },

  toggleMicrophone() {
    if (!this.recognition) {
      window.showToast('Speech recognition is not supported in this browser.', 'warning');
      return;
    }

    if (this.isRecording) {
      this.recognition.stop();
      this.stopRecording();
    } else {
      try {
        this.recognition.start();
      } catch (e) {
        console.error('Error starting speech recognition:', e);
      }
    }
  },

  stopRecording() {
    this.isRecording = false;
    const micBtn = document.getElementById('mic-toggle-btn');
    const indicator = document.getElementById('voice-status-indicator');
    if (micBtn) {
      micBtn.classList.remove('recording');
      micBtn.innerHTML = '🎙️ Speak Answer';
    }
    if (indicator) indicator.classList.remove('active');
  },

  // ============================================================================
  // Hint Toggle
  // ============================================================================
  toggleHint() {
    const hintBox = document.getElementById('question-hint-box');
    if (hintBox) {
      hintBox.style.display = hintBox.style.display === 'none' ? 'block' : 'none';
    }
  },

  // ============================================================================
  // Submit Answer & Evaluation
  // ============================================================================
  async submitAnswer() {
    this.stopSpeaking();
    this.stopRecording();

    const textarea = document.getElementById('answer-textarea');
    const answer = textarea ? textarea.value.trim() : '';

    if (!answer) {
      window.showToast('Please type or speak your answer before submitting.', 'warning');
      return;
    }

    const currentQ = this.questions[this.currentIndex];
    const submitBtn = document.getElementById('submit-answer-btn');
    submitBtn.innerHTML = 'Evaluating Answer with AI...';
    submitBtn.disabled = true;

    try {
      const res = await fetch(`/api/interview/${this.interviewId}/submit-answer`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question_id: currentQ.id,
          user_answer: answer,
        }),
      });

      const result = await res.json();
      if (!res.ok) {
        throw new Error(result.error || 'Evaluation failed.');
      }

      this.displayEvaluation(result.data);
    } catch (err) {
      window.showToast(err.message, 'error');
    } finally {
      submitBtn.innerHTML = 'Submit Answer ➔';
      submitBtn.disabled = false;
    }
  },

  displayEvaluation(data) {
    const evalData = data.evaluation;

    // Populate Scores
    document.getElementById('eval-score-overall').textContent = `${Math.round(evalData.overall_score)}%`;
    document.getElementById('eval-score-correctness').textContent = `${Math.round(evalData.correctness_score)}%`;
    document.getElementById('eval-score-technical').textContent = `${Math.round(evalData.technical_score)}%`;
    document.getElementById('eval-score-clarity').textContent = `${Math.round(evalData.clarity_score)}%`;
    document.getElementById('eval-score-completeness').textContent = `${Math.round(evalData.completeness_score)}%`;

    // Feedback Text
    document.getElementById('eval-feedback-text').textContent = evalData.feedback;

    // Strengths
    const strengthsEl = document.getElementById('eval-strengths-list');
    strengthsEl.innerHTML = (evalData.strengths || []).map(s => `<li>${s}</li>`).join('');

    // Improvements
    const improvementsEl = document.getElementById('eval-improvements-list');
    improvementsEl.innerHTML = (evalData.improvements || []).map(i => `<li>${i}</li>`).join('');

    // Model Answer
    document.getElementById('eval-model-answer').textContent = evalData.model_answer || 'N/A';

    // Show/Hide Next Question or View Report button
    const nextBtn = document.getElementById('next-question-btn');
    const viewReportBtn = document.getElementById('view-final-report-btn');

    if (data.is_completed || this.currentIndex >= this.questions.length - 1) {
      if (nextBtn) nextBtn.style.display = 'none';
      if (viewReportBtn) viewReportBtn.style.display = 'inline-flex';
      this.finalReportData = data.final_report;
    } else {
      if (nextBtn) nextBtn.style.display = 'inline-flex';
      if (viewReportBtn) viewReportBtn.style.display = 'none';
    }

    // Display evaluation card
    document.getElementById('evaluation-result-card').scrollIntoView({ behavior: 'smooth' });
    document.getElementById('evaluation-result-container').style.display = 'block';
  },

  advanceToNextQuestion() {
    if (this.currentIndex < this.questions.length - 1) {
      this.currentIndex += 1;
      this.renderCurrentQuestion();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  },

  async openFinalReport() {
    try {
      const res = await fetch(`/api/interview/${this.interviewId}/report`);
      const result = await res.json();
      if (!res.ok) throw new Error(result.error || 'Failed to fetch final report.');

      this.renderFinalAssessment(result.data);
      window.switchTab('report');
    } catch (e) {
      window.showToast(e.message, 'error');
    }
  },

  // ============================================================================
  // Final Comprehensive Assessment View
  // ============================================================================
  renderFinalAssessment(interviewData) {
    const overallScore = Math.round(interviewData.overall_score || 0);

    // Score Circle
    const scoreCircle = document.getElementById('report-score-circle');
    if (scoreCircle) {
      scoreCircle.style.setProperty('--percent', overallScore);
    }
    const scoreNum = document.getElementById('report-score-num');
    if (scoreNum) scoreNum.textContent = `${overallScore}%`;

    // Candidate & Target Role Info
    const candidateNameEl = document.getElementById('report-candidate-name');
    if (candidateNameEl) {
      candidateNameEl.textContent = `${interviewData.candidate_name || 'Candidate'} • ${interviewData.target_role} (${interviewData.difficulty})`;
    }

    // Summary Notes
    const summaryNotesEl = document.getElementById('report-summary-notes');
    if (summaryNotesEl) {
      summaryNotesEl.textContent = interviewData.summary_notes || 'Interview evaluation completed.';
    }

    // Detailed Metric Breakdown Bars
    const corrBar = document.getElementById('report-bar-correctness');
    const corrVal = document.getElementById('report-val-correctness');
    if (corrBar && corrVal) {
      const v = Math.round(interviewData.correctness_avg || 0);
      corrBar.style.width = `${v}%`;
      corrVal.textContent = `${v}%`;
    }

    const techBar = document.getElementById('report-bar-technical');
    const techVal = document.getElementById('report-val-technical');
    if (techBar && techVal) {
      const v = Math.round(interviewData.technical_avg || 0);
      techBar.style.width = `${v}%`;
      techVal.textContent = `${v}%`;
    }

    const clarBar = document.getElementById('report-bar-clarity');
    const clarVal = document.getElementById('report-val-clarity');
    if (clarBar && clarVal) {
      const v = Math.round(interviewData.clarity_avg || 0);
      clarBar.style.width = `${v}%`;
      clarVal.textContent = `${v}%`;
    }

    const compBar = document.getElementById('report-bar-completeness');
    const compVal = document.getElementById('report-val-completeness');
    if (compBar && compVal) {
      const v = Math.round(interviewData.completeness_avg || 0);
      compBar.style.width = `${v}%`;
      compVal.textContent = `${v}%`;
    }

    // Strengths & Weaknesses
    const strengthsEl = document.getElementById('report-strengths-container');
    if (strengthsEl) {
      const list = interviewData.strengths || [];
      strengthsEl.innerHTML = list.map(s => `<li style="margin-bottom:0.4rem;">${s}</li>`).join('');
    }

    const weaknessesEl = document.getElementById('report-weaknesses-container');
    if (weaknessesEl) {
      const list = interviewData.weaknesses || [];
      weaknessesEl.innerHTML = list.map(w => `<li style="margin-bottom:0.4rem;">${w}</li>`).join('');
    }

    // Study Roadmap Topics
    const studyGrid = document.getElementById('report-study-grid');
    if (studyGrid) {
      const topics = interviewData.study_topics || [];
      studyGrid.innerHTML = topics.map((t, idx) => `
        <div class="study-topic-card">
          <div class="study-topic-title">
            <span class="badge badge-primary">Module ${idx + 1}</span>
            <span>${t}</span>
          </div>
          <p style="font-size: 0.82rem; color: var(--text-muted);">
            Recommended study focus to strengthen technical depth for ${interviewData.target_role} roles.
          </p>
        </div>
      `).join('');
    }

    // Question-by-Question Audit Accordion
    const questionsListEl = document.getElementById('report-questions-audit');
    if (questionsListEl) {
      const qs = interviewData.questions || [];
      questionsListEl.innerHTML = qs.map(q => `
        <div class="glass-card" style="margin-bottom: 1rem; padding: 1.25rem;">
          <div style="display:flex; justify-content:space-between; margin-bottom: 0.5rem; align-items:center;">
            <strong style="color:var(--text-accent); font-size:0.95rem;">Question ${q.question_index}: ${q.category}</strong>
            <span class="badge badge-success">Score: ${Math.round(q.overall_score || 0)}%</span>
          </div>
          <p style="font-weight:600; color:var(--text-primary); margin-bottom: 0.75rem;">${q.question_text}</p>
          <div style="background:rgba(11, 17, 32, 0.6); padding: 0.85rem; border-radius:var(--radius-sm); margin-bottom: 0.75rem;">
            <span style="font-size:0.78rem; text-transform:uppercase; color:var(--text-muted); display:block; margin-bottom:0.25rem;">Your Answer:</span>
            <p style="font-size:0.85rem; color:var(--text-secondary);">${q.user_answer || 'No answer submitted.'}</p>
          </div>
          <div style="background:rgba(99, 102, 241, 0.08); padding: 0.85rem; border-radius:var(--radius-sm); border-left:3px solid var(--primary);">
            <span style="font-size:0.78rem; text-transform:uppercase; color:var(--text-accent); display:block; margin-bottom:0.25rem;">Coach Evaluation:</span>
            <p style="font-size:0.85rem; color:var(--text-primary); margin-bottom:0.4rem;">${q.feedback_text || ''}</p>
            <p style="font-size:0.82rem; color:var(--text-secondary);"><strong>Model Answer:</strong> ${q.model_answer || ''}</p>
          </div>
        </div>
      `).join('');
    }
  }
};

document.addEventListener('DOMContentLoaded', () => {
  InterviewController.init();
});

window.InterviewController = InterviewController;
